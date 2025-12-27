from django.shortcuts import render
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth.models import User
from rest_framework.permissions import AllowAny
from .models import *
from .serializers import *
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework_simplejwt.views import TokenObtainPairView

# Create your views here.
@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    username = request.data.get('username')
    email = request.data.get('email')
    password = request.data.get('password')
    if not username or not password:
        return Response({"error":"provide username & password"}, status=400)
    user = User.objects.create_user(username=username, email=email, password=password)
    return Response({"msg":"user created","id":user.id})

# PostViewSet
class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all().order_by('-created_at')
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    parser_classes = [JSONParser,MultiPartParser, FormParser]

    def perform_create(self, serializer):
        post = serializer.save(user=self.request.user)
        tags = self.request.data.get('hashtags')
        if tags:
            if isinstance(tags, str):
                tags = tags.split(',')
            for t in tags:
                tag_obj, _ = Hashtag.objects.get_or_create(tag=t.strip().lstrip('#'))
                tag_obj.posts.add(post)

    @action(detail=True, methods=['POST'], permission_classes=[permissions.IsAuthenticated])
    def upload_media(self, request, pk=None):
        post = self.get_object()
        files = request.FILES.getlist('files')
        for f in files:
            PostMedia.objects.create(post=post, file=f, mime_type=f.content_type)
        return Response({"msg":"uploaded"})

    @action(detail=True, methods=['POST'], permission_classes=[permissions.IsAuthenticated])
    def react(self, request, pk=None):
        post = self.get_object()
        typ = request.data.get('type','like')
        obj, created = PostReaction.objects.update_or_create(user=request.user, post=post, defaults={'type':typ})
        return Response({'status':'reacted','type':typ})


# CommentViewSet
class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.all().order_by('-created_at')
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# Follow endpoint
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def follow_user(request):
    target_id = request.data.get('target')
    target = get_object_or_404(User, id=target_id)
    if target == request.user:
        return Response({"error":"cannot follow yourself"}, status=400)
    Follow.objects.get_or_create(follower=request.user, following=target)
    Notification.objects.create(to_user=target, from_user=request.user, notif_type='follow', message=f"{request.user.username} followed you")
    return Response({"msg":"followed"})


# Conversation & Message
class ConversationViewSet(viewsets.ModelViewSet):
    queryset = Conversation.objects.all()
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        users = request.data.get('participants', [])
        conv = Conversation.objects.create()
        conv.participants.set(User.objects.filter(id__in=users))
        conv.participants.add(request.user)
        conv.save()
        return Response(ConversationSerializer(conv).data)


class MessageViewSet(viewsets.ModelViewSet):
    queryset = Message.objects.all().order_by('created_at')
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def perform_create(self, serializer):
        msg = serializer.save(sender=self.request.user)
        for u in msg.conv.participants.exclude(id=self.request.user.id):
            Notification.objects.create(to_user=u, from_user=self.request.user, notif_type='message', message='New message')


# Notification list
class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Notification.objects.filter(to_user=self.request.user).order_by('-created_at')
