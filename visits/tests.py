from datetime import timedelta

from django.urls import reverse

from core.testing import AdminTestCase, make_prisoner

from .models import VisitRequest


class VisitTests(AdminTestCase):
    def setUp(self):
        super().setUp()
        self.prisoner = make_prisoner()

    def data(self, **kw):
        d = {'prisoner': self.prisoner.pk, 'visitor_name': 'Mary Doe', 'visitor_phone': '+1 555 222 3333',
             'relationship': 'Parent', 'requested_date': (self.today + timedelta(days=3)).isoformat(),
             'requested_time': '10:30', 'purpose': 'Family visit', 'status': 'PENDING', 'admin_notes': ''}
        d.update(kw)
        return d

    def test_add(self):
        response = self.client.post(reverse('visits:add'), self.data())
        self.assertRedirects(response, reverse('visits:list'))
        self.assertEqual(VisitRequest.objects.get().visitor_name, 'Mary Doe')

    def test_past_date_rejected(self):
        response = self.client.post(reverse('visits:add'), self.data(requested_date=(self.today - timedelta(days=1)).isoformat()))
        self.assertContains(response, 'cannot be in the past')

    def test_approve_reject_complete(self):
        v = VisitRequest.objects.create(prisoner=self.prisoner, visitor_name='X', visitor_phone='+1 555 111 2222',
                                        relationship='Friend', requested_date=self.today, requested_time='09:00', purpose='p')
        for action, expected in (('APPROVED', 'APPROVED'), ('REJECTED', 'REJECTED'), ('COMPLETED', 'COMPLETED')):
            self.client.post(reverse('visits:set_status', args=[v.pk, action]))
            v.refresh_from_db()
            self.assertEqual(v.status, expected)

    def test_status_change_needs_post_and_valid_status(self):
        v = VisitRequest.objects.create(prisoner=self.prisoner, visitor_name='X', visitor_phone='+1 555 111 2222',
                                        relationship='Friend', requested_date=self.today, requested_time='09:00', purpose='p')
        self.assertEqual(self.client.get(reverse('visits:set_status', args=[v.pk, 'APPROVED'])).status_code, 405)
        self.client.post(reverse('visits:set_status', args=[v.pk, 'HACKED']))
        v.refresh_from_db()
        self.assertEqual(v.status, 'PENDING')

    def test_edit_delete_and_list_filter(self):
        v = VisitRequest.objects.create(prisoner=self.prisoner, visitor_name='X', visitor_phone='+1 555 111 2222',
                                        relationship='Friend', requested_date=self.today, requested_time='09:00', purpose='p')
        self.client.post(reverse('visits:edit', args=[v.pk]), self.data(visitor_name='Changed', status='APPROVED',
                                                                        requested_date=v.requested_date.isoformat()))
        v.refresh_from_db()
        self.assertEqual((v.visitor_name, v.status), ('Changed', 'APPROVED'))
        self.assertEqual(len(self.client.get(reverse('visits:list'), {'status': 'PENDING'}).context['page_obj']), 0)
        self.assertEqual(len(self.client.get(reverse('visits:list'), {'q': 'chang'}).context['page_obj']), 1)
        self.client.post(reverse('visits:delete', args=[v.pk]))
        self.assertEqual(VisitRequest.objects.count(), 0)
