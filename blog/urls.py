from django.urls import path

from .views import (
    BlogPostDetailView,
    BlogPostListCreateView,
    CategoryListCreateView,
    CommentDetailView,
    CommentListCreateView,
    LikeView,
    RegistrationView,
)


urlpatterns = [
    path("auth/register/", RegistrationView.as_view(), name="register"),
    path("categories/", CategoryListCreateView.as_view(), name="categories"),
    path("blogs/", BlogPostListCreateView.as_view(), name="blog-list-create"),
    path("blogs/<int:pk>/", BlogPostDetailView.as_view(), name="blog-detail"),
    path(
        "blogs/<int:post_id>/comments/",
        CommentListCreateView.as_view(),
        name="comment-list-create",
    ),
    path("comments/<int:pk>/", CommentDetailView.as_view(), name="comment-detail"),
    path("blogs/<int:post_id>/like/", LikeView.as_view(), name="blog-like"),
]
