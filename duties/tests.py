from datetime import timedelta

from django.urls import reverse

from core.testing import AdminTestCase

from .models import DutySchedule


class DutyTests(AdminTestCase):
    def data(self, **kw):
        d = {'staff_name': 'Officer Brooks', 'duty_type': 'Patrol', 'date': self.today.isoformat(),
             'start_time': '08:00', 'end_time': '16:00', 'location': 'Block A', 'notes': ''}
        d.update(kw)
        return d

    def test_add_edit_delete(self):
        response = self.client.post(reverse('duties:add'), self.data())
        self.assertRedirects(response, reverse('duties:list'))
        duty = DutySchedule.objects.get()
        self.client.post(reverse('duties:edit', args=[duty.pk]), self.data(location='Main Gate'))
        duty.refresh_from_db()
        self.assertEqual(duty.location, 'Main Gate')
        self.client.post(reverse('duties:delete', args=[duty.pk]))
        self.assertEqual(DutySchedule.objects.count(), 0)

    def test_same_start_and_end_rejected_but_night_shift_allowed(self):
        bad = self.client.post(reverse('duties:add'), self.data(end_time='08:00'))
        self.assertContains(bad, 'must be different')
        self.client.post(reverse('duties:add'), self.data(start_time='22:00', end_time='06:00'))
        self.assertTrue(DutySchedule.objects.get().is_overnight)

    def test_week_view_shows_duties_and_navigates(self):
        DutySchedule.objects.create(staff_name='Week Guy', duty_type='Patrol', date=self.today,
                                    start_time='08:00', end_time='16:00', location='Yard')
        page = self.client.get(reverse('duties:list'))
        self.assertContains(page, 'Week Guy')
        self.assertEqual(len(page.context['week_days']), 7)
        next_week = self.client.get(reverse('duties:list'), {'start': (self.today + timedelta(days=7)).isoformat()})
        self.assertNotContains(next_week, 'Week Guy')

    def test_list_view_filters(self):
        DutySchedule.objects.create(staff_name='Past Pete', duty_type='Patrol', date=self.today - timedelta(days=3),
                                    start_time='08:00', end_time='16:00', location='Yard')
        DutySchedule.objects.create(staff_name='Future Fran', duty_type='Escort', date=self.today + timedelta(days=3),
                                    start_time='08:00', end_time='16:00', location='Court')
        upcoming = self.client.get(reverse('duties:list'), {'view': 'list'})
        self.assertEqual([d.staff_name for d in upcoming.context['page_obj']], ['Future Fran'])
        past = self.client.get(reverse('duties:list'), {'view': 'list', 'when': 'past'})
        self.assertEqual([d.staff_name for d in past.context['page_obj']], ['Past Pete'])
        by_type = self.client.get(reverse('duties:list'), {'view': 'list', 'when': 'all', 'type': 'Escort'})
        self.assertEqual([d.staff_name for d in by_type.context['page_obj']], ['Future Fran'])

    def test_dashboard_counts_upcoming(self):
        DutySchedule.objects.create(staff_name='F', duty_type='Escort', date=self.today + timedelta(days=1),
                                    start_time='08:00', end_time='16:00', location='Court')
        stats = {s['label']: s['value'] for s in self.client.get(reverse('dashboard')).context['stats']}
        self.assertEqual(stats['Upcoming Duty Schedules'], 1)
