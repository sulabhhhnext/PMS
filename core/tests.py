from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .testing import AdminTestCase, make_prisoner

PROTECTED = ['dashboard', 'prisoners:list', 'prisoners:add', 'visits:list', 'visits:add', 'medical:list',
             'medical:add', 'complaints:list', 'complaints:add', 'duties:list', 'duties:add']


class AuthenticationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        User.objects.create_user('boss', password='pass12345', is_staff=True)
        User.objects.create_user('visitor', password='pass12345', is_staff=False)

    def test_anonymous_users_are_redirected_to_login(self):
        for name in PROTECTED:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertTrue(response.url.startswith(reverse('login')), name)

    def test_admin_can_sign_in_and_reach_dashboard(self):
        response = self.client.post(reverse('login'), {'username': 'boss', 'password': 'pass12345'})
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(reverse('login'), {'username': 'boss', 'password': 'nope'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a correct')

    def test_non_admin_account_cannot_sign_in(self):
        response = self.client.post(reverse('login'), {'username': 'visitor', 'password': 'pass12345'})
        self.assertContains(response, 'does not have administrator access')

    def test_non_admin_session_gets_403(self):
        visitor = get_user_model().objects.get(username='visitor')
        self.client.force_login(visitor)
        self.assertEqual(self.client.get(reverse('prisoners:list')).status_code, 403)

    def test_logout_requires_post_and_ends_session(self):
        self.client.login(username='boss', password='pass12345')
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)


class DashboardTests(AdminTestCase):
    def test_statistics_and_sidebar_user(self):
        make_prisoner()
        make_prisoner(first_name='Sam', status='RELEASED', release_date=self.today, sentence_end=self.today)
        response = self.client.get(reverse('dashboard'))
        stats = {s['label']: s['value'] for s in response.context['stats']}
        self.assertEqual(stats['Total Prisoners'], 2)
        self.assertEqual(stats['Active Prisoners'], 1)
        self.assertEqual(stats['Released Prisoners'], 1)
        self.assertContains(response, 'Ada')             # administrator name in the sidebar
        self.assertContains(response, 'Administrator')

    def test_active_sidebar_item_is_highlighted(self):
        response = self.client.get(reverse('prisoners:list'))
        self.assertContains(response, 'side-link active" href="/prisoners/"')
