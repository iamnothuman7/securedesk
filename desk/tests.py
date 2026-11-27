"""Behavior and security regression tests; all accounts/data are ephemeral."""
import secrets
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils.html import escape

from .models import Item


def item_data(**changes):
    data = {
        "title": "Revisar o ambiente de testes",
        "description": "Dados fictícios de teste.",
        "kind": Item.Kind.TASK,
        "status": Item.Status.OPEN,
        "priority": Item.Priority.MEDIUM,
        "due_date": "",
    }
    data.update(changes)
    return data


class AccountsFixture(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = secrets.token_urlsafe(24)
        cls.owner = get_user_model().objects.create_user("owner", password=cls.password)
        cls.other = get_user_model().objects.create_user(
            "other", password=secrets.token_urlsafe(24)
        )
        cls.own_item = Item.objects.create(owner=cls.owner, title="Anotação pessoal A")
        cls.other_item = Item.objects.create(
            owner=cls.other,
            title="Anotação privada B",
            description="Texto exclusivo da outra conta.",
            kind=Item.Kind.INCIDENT,
            priority=Item.Priority.CRITICAL,
            status=Item.Status.DONE,
        )


class AuthenticationTests(AccountsFixture):
    def test_anonymous_cannot_access_or_mutate_items(self):
        urls = [
            reverse("desk:dashboard"),
            reverse("desk:item_create"),
            reverse("desk:item_detail", args=[self.own_item.pk]),
            reverse("desk:item_update", args=[self.own_item.pk]),
            reverse("desk:item_delete", args=[self.own_item.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("login") + "?next="))
        for name in ("item_create", "item_update", "item_delete"):
            args = [] if name == "item_create" else [self.own_item.pk]
            response = self.client.post(reverse("desk:" + name, args=args), item_data())
            self.assertEqual(response.status_code, 302)
        self.assertEqual(Item.objects.count(), 2)
        self.own_item.refresh_from_db()
        self.assertEqual(self.own_item.title, "Anotação pessoal A")

    def test_login_uses_real_authentication_and_rejects_bad_credentials(self):
        rejected = self.client.post(
            reverse("login"), {"username": "owner", "password": secrets.token_urlsafe(24)}
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        accepted = self.client.post(
            reverse("login"), {"username": "owner", "password": self.password}
        )
        self.assertRedirects(accepted, reverse("desk:dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.owner.pk)

    def test_login_rejects_external_next_redirect(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "owner",
                "password": self.password,
                "next": "https://attacker.invalid/",
            },
        )
        self.assertRedirects(response, reverse("desk:dashboard"))

    def test_inactive_account_cannot_login(self):
        self.owner.is_active = False
        self.owner.save()
        response = self.client.post(
            reverse("login"), {"username": "owner", "password": self.password}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_registration_hashes_password_and_starts_session(self):
        password = secrets.token_urlsafe(24)
        response = self.client.post(
            reverse("register"),
            {"username": "new_member", "password1": password, "password2": password},
        )
        self.assertRedirects(response, reverse("desk:dashboard"))
        user = get_user_model().objects.get(username="new_member")
        self.assertNotEqual(user.password, password)
        self.assertTrue(user.check_password(password))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_weak_password_and_duplicate_username_are_rejected(self):
        short_password = secrets.token_urlsafe(3)
        response = self.client.post(
            reverse("register"),
            {
                "username": "new_member",
                "password1": short_password,
                "password2": short_password,
            },
        )
        self.assertIn("password2", response.context["form"].errors)
        response = self.client.post(
            reverse("register"),
            {"username": "owner", "password1": self.password, "password2": self.password},
        )
        self.assertIn("username", response.context["form"].errors)
        self.assertEqual(get_user_model().objects.count(), 2)

    def test_logout_requires_post_and_clears_session(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class OwnershipAndWorkflowTests(AccountsFixture):
    def setUp(self):
        self.client.force_login(self.owner)

    def test_dashboard_and_counts_only_include_current_owner(self):
        response = self.client.get(reverse("desk:dashboard"))
        self.assertContains(response, self.own_item.title)
        self.assertNotContains(response, self.other_item.title)
        self.assertEqual(response.context["stats"], {"total": 1, "open": 1, "progress": 0, "done": 0})
        self.assertEqual(list(response.context["page_obj"]), [self.own_item])

    def test_foreign_detail_edit_and_delete_pages_return_404(self):
        for name in ("item_detail", "item_update", "item_delete"):
            with self.subTest(view=name):
                response = self.client.get(reverse("desk:" + name, args=[self.other_item.pk]))
                self.assertEqual(response.status_code, 404)
                self.assertNotContains(response, self.other_item.title, status_code=404)

    def test_foreign_edit_and_delete_posts_cannot_modify_data(self):
        for name in ("item_update", "item_delete"):
            with self.subTest(view=name):
                response = self.client.post(
                    reverse("desk:" + name, args=[self.other_item.pk]),
                    item_data(title="Alteração indevida", owner=self.owner.pk),
                )
                self.assertEqual(response.status_code, 404)
        self.other_item.refresh_from_db()
        self.assertEqual(self.other_item.title, "Anotação privada B")
        self.assertEqual(self.other_item.owner_id, self.other.pk)

    def test_create_ignores_forged_owner_and_assigns_session_user(self):
        response = self.client.post(
            reverse("desk:item_create"), item_data(owner=self.other.pk)
        )
        item = Item.objects.get(title="Revisar o ambiente de testes")
        self.assertRedirects(response, reverse("desk:item_detail", args=[item.pk]))
        self.assertEqual(item.owner_id, self.owner.pk)

    def test_update_changes_own_item_without_transferring_ownership(self):
        response = self.client.post(
            reverse("desk:item_update", args=[self.own_item.pk]),
            item_data(
                title="Registro revisado",
                kind=Item.Kind.INCIDENT,
                status=Item.Status.PROGRESS,
                priority=Item.Priority.HIGH,
                due_date="2027-04-15",
                owner=self.other.pk,
            ),
        )
        self.assertRedirects(response, reverse("desk:item_detail", args=[self.own_item.pk]))
        self.own_item.refresh_from_db()
        self.assertEqual(self.own_item.owner_id, self.owner.pk)
        self.assertEqual(self.own_item.title, "Registro revisado")
        self.assertEqual(self.own_item.status, Item.Status.PROGRESS)
        self.assertEqual(str(self.own_item.due_date), "2027-04-15")

    def test_delete_get_is_confirmation_only_and_post_deletes_own_item(self):
        url = reverse("desk:item_delete", args=[self.own_item.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(Item.objects.filter(pk=self.own_item.pk).exists())
        self.assertRedirects(self.client.post(url), reverse("desk:dashboard"))
        self.assertFalse(Item.objects.filter(pk=self.own_item.pk).exists())
        self.assertTrue(Item.objects.filter(pk=self.other_item.pk).exists())

    def test_search_and_combined_filters_preserve_owner_scope(self):
        matching = Item.objects.create(
            owner=self.owner,
            title="Falha de autenticação fictícia",
            description="Revisar o laboratório",
            kind=Item.Kind.INCIDENT,
            status=Item.Status.PROGRESS,
            priority=Item.Priority.HIGH,
        )
        response = self.client.get(
            reverse("desk:dashboard"),
            {"q": "laboratório", "kind": "incident", "status": "progress", "priority": "high"},
        )
        self.assertEqual(list(response.context["page_obj"]), [matching])
        response = self.client.get(reverse("desk:dashboard"), {"q": self.other_item.title})
        self.assertEqual(response.context["page_obj"].paginator.count, 0)
        response = self.client.get(reverse("desk:dashboard"), {"q": "falha"})
        self.assertEqual(list(response.context["page_obj"]), [matching])

    def test_pagination_preserves_search_and_uses_only_owned_items(self):
        Item.objects.bulk_create(
            [Item(owner=self.owner, title=f"Paginar exemplo {i}") for i in range(13)]
        )
        Item.objects.create(owner=self.other, title="Paginar conteúdo privado")
        response = self.client.get(reverse("desk:dashboard"), {"q": "Paginar", "page": 2})
        self.assertEqual(response.context["page_obj"].paginator.count, 13)
        self.assertEqual(len(response.context["page_obj"]), 1)
        self.assertContains(response, "q=Paginar")
        self.assertNotContains(response, "Paginar conteúdo privado")

    def test_invalid_filter_does_not_expose_unfiltered_data(self):
        response = self.client.get(reverse("desk:dashboard"), {"priority": "unexpected"})
        self.assertIn("priority", response.context["filters"].errors)
        self.assertEqual(response.context["page_obj"].paginator.count, 0)

    def test_invalid_input_is_rejected_by_server_without_creating_records(self):
        cases = [
            ("title", "  "),
            ("title", "x" * 121),
            ("description", "x" * 5001),
            ("kind", "administrator"),
            ("status", "hidden"),
            ("priority", "urgent-unknown"),
            ("due_date", "not-a-date"),
        ]
        for field, value in cases:
            with self.subTest(field=field, size=len(value)):
                response = self.client.post(reverse("desk:item_create"), item_data(**{field: value}))
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertEqual(Item.objects.count(), 2)

    def test_invalid_edit_keeps_previous_values(self):
        response = self.client.post(
            reverse("desk:item_update", args=[self.own_item.pk]), item_data(title=" ")
        )
        self.assertIn("title", response.context["form"].errors)
        self.own_item.refresh_from_db()
        self.assertEqual(self.own_item.title, "Anotação pessoal A")

    def test_demo_seed_is_idempotent_and_does_not_create_accounts(self):
        call_command("seed_demo", username="owner", stdout=StringIO())
        count = Item.objects.filter(owner=self.owner).count()
        call_command("seed_demo", username="owner", stdout=StringIO())
        self.assertEqual(count, 7)
        self.assertEqual(Item.objects.filter(owner=self.owner).count(), count)
        self.assertEqual(get_user_model().objects.count(), 2)
        self.assertEqual(Item.objects.filter(owner=self.other).count(), 1)


class EscapingAndHeadersTests(AccountsFixture):
    def setUp(self):
        self.client.force_login(self.owner)

    def test_stored_markup_is_escaped_in_detail_list_and_edit(self):
        title = '<script>alert("test")</script>'
        description = '<img src=x onerror="alert(1)">'
        self.client.post(
            reverse("desk:item_create"), item_data(title=title, description=description)
        )
        item = Item.objects.get(title=title)
        urls = [
            reverse("desk:dashboard"),
            reverse("desk:item_detail", args=[item.pk]),
            reverse("desk:item_update", args=[item.pk]),
            reverse("desk:item_delete", args=[item.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, escape(title))
                self.assertNotContains(response, title)
                self.assertNotContains(response, description)
        response = self.client.get(reverse("desk:item_detail", args=[item.pk]))
        self.assertContains(response, escape(description))

    def test_reflected_search_markup_is_escaped(self):
        payload = '"><script>alert("search")</script>'
        response = self.client.get(reverse("desk:dashboard"), {"q": payload})
        self.assertContains(response, escape(payload))
        self.assertNotContains(response, payload)

    def test_authenticated_response_is_not_cacheable_and_has_security_headers(self):
        response = self.client.get(reverse("desk:dashboard"))
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        self.assertIn("object-src 'none'", response.headers["Content-Security-Policy"])
        self.assertNotIn("'unsafe-inline'", response.headers["Content-Security-Policy"])


class CsrfTests(AccountsFixture):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.owner)

    def token(self, url=None):
        self.client.get(url or reverse("desk:item_create"))
        return self.client.cookies["csrftoken"].value

    def test_create_rejects_missing_and_invalid_csrf_token(self):
        for token in (None, secrets.token_hex(32)):
            with self.subTest(has_token=bool(token)):
                data = item_data()
                if token:
                    data["csrfmiddlewaretoken"] = token
                response = self.client.post(reverse("desk:item_create"), data)
                self.assertEqual(response.status_code, 403)
        self.assertEqual(Item.objects.count(), 2)

    def test_valid_csrf_token_allows_create(self):
        response = self.client.post(
            reverse("desk:item_create"),
            item_data(csrfmiddlewaretoken=self.token()),
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Item.objects.filter(owner=self.owner, title="Revisar o ambiente de testes").exists())
        self.assertTrue(self.client.cookies["csrftoken"]["httponly"])
        self.assertEqual(self.client.cookies["csrftoken"]["samesite"], "Lax")

    def test_update_and_delete_reject_missing_csrf_without_mutation(self):
        for name in ("item_update", "item_delete"):
            with self.subTest(view=name):
                response = self.client.post(
                    reverse("desk:" + name, args=[self.own_item.pk]), item_data()
                )
                self.assertEqual(response.status_code, 403)
        self.own_item.refresh_from_db()
        self.assertEqual(self.own_item.title, "Anotação pessoal A")

    def test_valid_csrf_allows_update_then_delete(self):
        token = self.token()
        response = self.client.post(
            reverse("desk:item_update", args=[self.own_item.pk]),
            item_data(title="Concluída com token", status="done", csrfmiddlewaretoken=token),
        )
        self.assertEqual(response.status_code, 302)
        self.own_item.refresh_from_db()
        self.assertEqual(self.own_item.status, Item.Status.DONE)
        response = self.client.post(
            reverse("desk:item_delete", args=[self.own_item.pk]),
            {"csrfmiddlewaretoken": token},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Item.objects.filter(pk=self.own_item.pk).exists())

    def test_untrusted_origin_is_rejected_even_with_valid_token(self):
        response = self.client.post(
            reverse("desk:item_create"),
            item_data(csrfmiddlewaretoken=self.token()),
            HTTP_ORIGIN="https://attacker.invalid",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Item.objects.count(), 2)

    def test_login_registration_and_logout_are_csrf_protected(self):
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 403)
        self.assertIn("_auth_user_id", self.client.session)
        self.client.logout()
        for name in ("login", "register"):
            with self.subTest(view=name):
                response = self.client.post(
                    reverse(name),
                    {
                        "username": "owner",
                        "password": self.password,
                        "password1": self.password,
                        "password2": self.password,
                    },
                )
                self.assertEqual(response.status_code, 403)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(get_user_model().objects.count(), 2)
