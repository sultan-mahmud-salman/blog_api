from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import BlogPost, Category, Comment, Like

User = get_user_model()


class BlogAPITests(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(username="author", password="author-pass-123")
        self.other_user = User.objects.create_user(username="reader", password="reader-pass-123")
        self.category = Category.objects.create(name="Technology")
        self.post = BlogPost.objects.create(
            author=self.author,
            category=self.category,
            title="A sample blog post",
            content="Useful content for the blog API.",
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(user=user or self.author)

    def test_registration_and_jwt_login(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "new-user",
                "email": "new@example.com",
                "password": "secure-pass-123",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_user = User.objects.get(username="new-user")
        self.assertTrue(new_user.check_password("secure-pass-123"))

        response = self.client.post(
            "/api/auth/token/",
            {"username": "new-user", "password": "secure-pass-123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_blog_create_update_delete_and_owner_permissions(self):
        self.authenticate()
        response = self.client.post(
            "/api/blogs/",
            {"category": self.category.id, "title": "My post", "content": "Post body"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        post_id = response.data["id"]

        self.client.force_authenticate(user=self.other_user)
        response = self.client.patch(
            f"/api/blogs/{post_id}/",
            {"title": "Changed by another user"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(BlogPost.objects.get(pk=post_id).title, "My post")

        self.client.force_authenticate(user=self.author)
        response = self.client.patch(
            f"/api/blogs/{post_id}/",
            {"title": "Updated title"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Updated title")

        response = self.client.delete(f"/api/blogs/{post_id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(BlogPost.objects.filter(pk=post_id).exists())

    def test_blog_list_search_and_pagination(self):
        for index in range(11):
            BlogPost.objects.create(
                author=self.author,
                category=self.category,
                title=f"Searchable story {index}",
                content="Matching body",
            )
        response = self.client.get("/api/blogs/?search=searchable&page=1")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 11)
        self.assertEqual(len(response.data["results"]), 10)

        response = self.client.get("/api/blogs/?search=sample")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.post.id)

    def test_comment_create_and_author_only_edits(self):
        self.authenticate()
        response = self.client.post(
            f"/api/blogs/{self.post.id}/comments/",
            {"content": "A useful comment"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        comment_id = response.data["id"]
        self.assertEqual(response.data["author"], self.author.username)
        self.assertEqual(self.client.get(f"/api/blogs/{self.post.id}/").data["comment_count"], 1)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.patch(
            f"/api/comments/{comment_id}/",
            {"content": "Unauthorized edit"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Comment.objects.get(pk=comment_id).content, "A useful comment")

    def test_like_is_unique_and_can_be_removed(self):
        self.authenticate(user=self.other_user)
        response = self.client.post(f"/api/blogs/{self.post.id}/like/")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Like.objects.filter(post=self.post).count(), 1)
        detail = self.client.get(f"/api/blogs/{self.post.id}/")
        self.assertEqual(detail.data["like_count"], 1)

        response = self.client.post(f"/api/blogs/{self.post.id}/like/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Like.objects.filter(post=self.post).count(), 1)

        response = self.client.delete(f"/api/blogs/{self.post.id}/like/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Like.objects.filter(post=self.post).exists())

    def test_category_permissions_and_api_docs(self):
        self.authenticate()
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(
            "/api/categories/",
            {"name": "Science"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="admin-pass-123",
        )
        self.client.force_authenticate(user=admin)
        response = self.client.post(
            "/api/categories/",
            {"name": "Science"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get("/api/schema/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/docs/").status_code, status.HTTP_200_OK)
