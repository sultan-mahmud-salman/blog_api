from django.contrib.auth import get_user_model
from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view

from .models import BlogPost, Category, Comment, Like
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    BlogPostSerializer,
    CategorySerializer,
    CommentSerializer,
    LikeResponseSerializer,
    RegistrationSerializer,
)

User = get_user_model()


class RegistrationView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]


class CategoryListCreateView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]


class BlogPostListCreateView(generics.ListCreateAPIView):
    serializer_class = BlogPostSerializer
    search_fields = ["title", "content", "category__name", "author__username"]
    ordering_fields = ["created_at", "updated_at", "title"]

    def get_queryset(self):
        return (
            BlogPost.objects.select_related("author", "category")
            .annotate(like_count=Count("likes", distinct=True))
            .annotate(comment_count=Count("comments", distinct=True))
            .order_by("-created_at", "-pk")
        )

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class BlogPostDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BlogPostSerializer
    permission_classes = [IsAuthorOrReadOnly]

    def get_queryset(self):
        return (
            BlogPost.objects.select_related("author", "category")
            .annotate(like_count=Count("likes", distinct=True))
            .annotate(comment_count=Count("comments", distinct=True))
            .order_by("-created_at", "-pk")
        )


class CommentListCreateView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer

    def get_queryset(self):
        return Comment.objects.filter(post_id=self.kwargs["post_id"]).select_related("author")

    def perform_create(self, serializer):
        post = get_object_or_404(BlogPost, pk=self.kwargs["post_id"])
        serializer.save(author=self.request.user, post=post)


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Comment.objects.select_related("author", "post")
    serializer_class = CommentSerializer
    permission_classes = [IsAuthorOrReadOnly]


@extend_schema_view(
    post=extend_schema(tags=["Like"]),
    delete=extend_schema(tags=["Like"]),
)
class LikeView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LikeResponseSerializer

    @extend_schema(
        request=None,
        responses={
            status.HTTP_201_CREATED: LikeResponseSerializer,
            status.HTTP_400_BAD_REQUEST: LikeResponseSerializer,
        },
    )
    def post(self, request, post_id):
        post = get_object_or_404(BlogPost, pk=post_id)
        _, created = Like.objects.get_or_create(post=post, user=request.user)
        if not created:
            raise ValidationError({"detail": "You have already liked this post."})
        return Response({"detail": "Post liked."}, status=status.HTTP_201_CREATED)

    @extend_schema(
        request=None,
        responses={
            status.HTTP_204_NO_CONTENT: None,
            status.HTTP_404_NOT_FOUND: LikeResponseSerializer,
        },
    )
    def delete(self, request, post_id):
        deleted, _ = Like.objects.filter(post_id=post_id, user=request.user).delete()
        if not deleted:
            return Response(
                {"detail": "You have not liked this post."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
