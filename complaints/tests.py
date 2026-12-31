from django.urls import reverse

from core.testing import AdminTestCase, make_prisoner

from .models import Complaint


class ComplaintTests(AdminTestCase):
    def setUp(self):
        super().setUp()
        self.prisoner = make_prisoner()

    def add(self):
        self.client.post(reverse('complaints:add'), {
            'prisoner': self.prisoner.pk, 'complaint_type': 'Food', 'date_submitted': self.today.isoformat(),
            'description': 'Cold meals', 'status': 'PENDING', 'admin_response': ''})
        return Complaint.objects.get()

    def test_add_generates_id(self):
        self.assertEqual(self.add().complaint_id, 'C001')

    def test_respond_and_change_status(self):
        c = self.add()
        response = self.client.post(reverse('complaints:detail', args=[c.pk]),
                                    {'status': 'RESOLVED', 'admin_response': 'Fixed the kitchen schedule.'})
        self.assertRedirects(response, reverse('complaints:detail', args=[c.pk]))
        c.refresh_from_db()
        self.assertEqual((c.status, c.admin_response), ('RESOLVED', 'Fixed the kitchen schedule.'))

    def test_resolving_requires_a_response(self):
        c = self.add()
        response = self.client.post(reverse('complaints:detail', args=[c.pk]), {'status': 'RESOLVED', 'admin_response': ' '})
        self.assertContains(response, 'Write a response')
        c.refresh_from_db()
        self.assertEqual(c.status, 'PENDING')

    def test_delete_and_search(self):
        c = self.add()
        self.assertEqual(len(self.client.get(reverse('complaints:list'), {'q': 'cold'}).context['page_obj']), 1)
        self.assertEqual(len(self.client.get(reverse('complaints:list'), {'q': 'C001'}).context['page_obj']), 1)
        self.client.post(reverse('complaints:delete', args=[c.pk]))
        self.assertEqual(Complaint.objects.count(), 0)
