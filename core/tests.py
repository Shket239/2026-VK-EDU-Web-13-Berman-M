from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, RequestFactory, override_settings
from PIL import Image

from .pagination import paginate


class PaginationTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_pages_do_not_overlap_and_keep_last_partial_page(self):
        objects = list(range(23))
        pages = [paginate(objects, self.factory.get("/", {"page": i})) for i in (1, 2, 3)]
        self.assertEqual([list(page) for page in pages], [objects[:10], objects[10:20], objects[20:]])
        self.assertEqual(pages[0].paginator.num_pages, 3)

    def test_invalid_page_values_fall_back_to_first_page(self):
        for value in ("", "abc", "1.5", "0", "-1", "999", "9" * 5000):
            with self.subTest(value=value[:20]):
                page = paginate(list(range(23)), self.factory.get("/", {"page": value}))
                self.assertEqual(page.number, 1)
                self.assertEqual(list(page), list(range(10)))

    def test_missing_parameter_and_empty_collection(self):
        page = paginate([], self.factory.get("/"))
        self.assertEqual(page.number, 1)
        self.assertEqual(list(page), [])
        self.assertEqual(page.paginator.num_pages, 1)

    def test_custom_page_size(self):
        page = paginate(list(range(23)), self.factory.get("/", {"page": 2}), 20)
        self.assertEqual(list(page), [20, 21, 22])


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class AccountTests(TestCase):
    def test_signup_validation_and_profile_creation(self):
        fields = {"username": "student", "email": "student@example.test", "nick": "Студент"}
        invalid = self.client.post("/signup/", {**fields, "password1": "123", "password2": "123"})
        self.assertTrue(invalid.context["form"].errors)
        self.assertEqual(invalid.context["form"]["nick"].value(), "Студент")
        self.assertFalse(User.objects.filter(username="student").exists())
        password = "wheel-lamp-98-forest"
        response = self.client.post("/signup/", {**fields, "password1": password, "password2": password})
        self.assertRedirects(response, "/")
        self.assertEqual(User.objects.get(username="student").profile.nick, "Студент")

    def test_login_next_and_logout(self):
        credentials = {"username": "student", "password": "wheel-lamp-98-forest"}
        User.objects.create_user(**credentials)
        self.assertRedirects(self.client.post("/login/?next=/hot/", credentials), "/hot/")
        self.assertRedirects(self.client.post("/logout/", {"next": "/hot/?page=1"}), "/hot/?page=1")
        self.assertRedirects(self.client.post("/login/", {**credentials, "next": "//example.org"}), "/")

    def test_profile_upload(self):
        user = User.objects.create_user(username="student")
        self.client.force_login(user)
        image = BytesIO()
        Image.new("RGB", (4, 4)).save(image, format="PNG")
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            fields = {"email": "student@example.test", "nick": "Студент"}
            bad = SimpleUploadedFile("avatar.gif", image.getvalue())
            response = self.client.post("/profile/", {**fields, "avatar": bad})
            self.assertIn("avatar", response.context["form"].errors)
            photo = SimpleUploadedFile("avatar.png", image.getvalue(), "image/png")
            self.assertRedirects(self.client.post("/profile/", {**fields, "avatar": photo}), "/profile/")
            user.refresh_from_db()
            self.assertEqual(user.email, fields["email"])
            self.assertNotEqual(user.profile.avatar.name, "avatars/avatar.png")
            self.assertTrue(user.profile.avatar.storage.exists(user.profile.avatar.name))
            self.assertContains(self.client.get("/profile/"), user.profile.avatar.url)
