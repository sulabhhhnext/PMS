from django.urls import reverse

from core.testing import AdminTestCase, make_prisoner

from .models import MedicalRequest


class MedicalTests(AdminTestCase):
    def setUp(self):
        super().setUp()
        self.prisoner = make_prisoner()

    def test_add_update_status_delete(self):
        response = self.client.post(reverse('medical:add'), {
            'prisoner': self.prisoner.pk, 'request_date': self.today.isoformat(), 'medical_issue': 'Toothache',
            'priority': 'HIGH', 'assigned_staff': 'Dr. Carter', 'status': 'PENDING', 'notes': ''})
        self.assertRedirects(response, reverse('medical:list'))
        m = MedicalRequest.objects.get()
        self.client.post(reverse('medical:set_status', args=[m.pk, 'IN_PROGRESS']))
        m.refresh_from_db()
        self.assertEqual(m.status, 'IN_PROGRESS')
        self.client.post(reverse('medical:set_status', args=[m.pk, 'COMPLETED']))
        m.refresh_from_db()
        self.assertEqual(m.status, 'COMPLETED')
        self.assertContains(self.client.get(reverse('medical:list')), 'Toothache')
        self.client.post(reverse('medical:delete', args=[m.pk]))
        self.assertEqual(MedicalRequest.objects.count(), 0)

    def test_edit_and_filters(self):
        m = MedicalRequest.objects.create(prisoner=self.prisoner, medical_issue='Rash', priority='LOW')
        self.client.post(reverse('medical:edit', args=[m.pk]), {
            'prisoner': self.prisoner.pk, 'request_date': self.today.isoformat(), 'medical_issue': 'Bad rash',
            'priority': 'EMERGENCY', 'assigned_staff': '', 'status': 'PENDING', 'notes': 'n'})
        m.refresh_from_db()
        self.assertEqual((m.medical_issue, m.priority), ('Bad rash', 'EMERGENCY'))
        self.assertEqual(len(self.client.get(reverse('medical:list'), {'priority': 'EMERGENCY'}).context['page_obj']), 1)
        self.assertEqual(len(self.client.get(reverse('medical:list'), {'priority': 'LOW'}).context['page_obj']), 0)
