import os
from datetime import timedelta

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from core.testing import AdminTestCase, make_image, make_prisoner, prisoner_form_data

from .models import Prisoner


class PrisonerModelTests(TestCase):
    def test_ids_are_generated_in_sequence(self):
        self.assertEqual(make_prisoner().prisoner_id, 'P001')
        self.assertEqual(make_prisoner(first_name='B').prisoner_id, 'P002')

    def test_age_is_calculated(self):
        from datetime import date
        p = make_prisoner(date_of_birth=date(date.today().year - 30, 1, 1))
        self.assertIn(p.age, (30, 29))


class PrisonerCrudTests(AdminTestCase):
    def test_add_prisoner_saves_and_redirects(self):
        response = self.client.post(reverse('prisoners:add'), prisoner_form_data(photo=make_image()))
        self.assertRedirects(response, reverse('prisoners:list'))
        p = Prisoner.objects.get()
        self.assertEqual(p.prisoner_id, 'P001')
        self.assertTrue(p.photo.name.startswith('prisoner_photos/'))
        self.assertTrue(os.path.exists(os.path.join(settings.MEDIA_ROOT, p.photo.name)))

    def test_uploaded_photo_is_displayed_in_list_and_profile(self):
        self.client.post(reverse('prisoners:add'), prisoner_form_data(photo=make_image()))
        p = Prisoner.objects.get()
        self.assertContains(self.client.get(reverse('prisoners:list')), p.photo.url)
        self.assertContains(self.client.get(reverse('prisoners:detail', args=[p.pk])), p.photo.url)

    def test_duplicate_id_is_rejected(self):
        make_prisoner(prisoner_id='P900')
        response = self.client.post(reverse('prisoners:add'), prisoner_form_data(prisoner_id='p900'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already exists')
        self.assertEqual(Prisoner.objects.count(), 1)

    def test_validation_errors_are_shown(self):
        bad = prisoner_form_data(sentence_end='2020-01-01', first_name='')
        response = self.client.post(reverse('prisoners:add'), bad)
        self.assertContains(response, 'cannot be before the start date')
        self.assertContains(response, 'This field is required')
        self.assertEqual(Prisoner.objects.count(), 0)

    def test_released_status_needs_release_date(self):
        response = self.client.post(reverse('prisoners:add'), prisoner_form_data(status='RELEASED'))
        self.assertContains(response, 'Enter the release date')

    def test_non_image_upload_is_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        fake = SimpleUploadedFile('evil.png', b'this is not an image', content_type='image/png')
        response = self.client.post(reverse('prisoners:add'), prisoner_form_data(photo=fake))
        self.assertEqual(Prisoner.objects.count(), 0)
        self.assertEqual(response.status_code, 200)

    def test_wrong_extension_is_rejected(self):
        response = self.client.post(reverse('prisoners:add'), prisoner_form_data(photo=make_image('x.gif', 'GIF')))
        self.assertEqual(Prisoner.objects.count(), 0)
        self.assertContains(response, 'not allowed')

    def test_edit_form_is_prefilled_and_saves(self):
        p = make_prisoner()
        page = self.client.get(reverse('prisoners:edit', args=[p.pk]))
        self.assertContains(page, 'value="John"')
        self.assertContains(page, 'value="1990-05-20"')
        data = prisoner_form_data(first_name='Johnny', last_name='Doe', gender='M', offence='Assault', status='TRANSFERRED')
        response = self.client.post(reverse('prisoners:edit', args=[p.pk]), data)
        self.assertRedirects(response, reverse('prisoners:detail', args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual((p.first_name, p.offence, p.status), ('Johnny', 'Assault', 'TRANSFERRED'))
        self.assertEqual(p.prisoner_id, 'P001')                      # ID never changes

    def test_replacing_and_removing_photo_deletes_old_file(self):
        self.client.post(reverse('prisoners:add'), prisoner_form_data(photo=make_image()))
        p = Prisoner.objects.get()
        old_path = os.path.join(settings.MEDIA_ROOT, p.photo.name)
        self.client.post(reverse('prisoners:edit', args=[p.pk]), prisoner_form_data(photo=make_image('b.png')))
        p.refresh_from_db()
        self.assertFalse(os.path.exists(old_path))
        self.assertTrue(os.path.exists(os.path.join(settings.MEDIA_ROOT, p.photo.name)))
        new_path = os.path.join(settings.MEDIA_ROOT, p.photo.name)
        self.client.post(reverse('prisoners:edit', args=[p.pk]), prisoner_form_data(remove_photo='on'))
        p.refresh_from_db()
        self.assertFalse(p.photo)
        self.assertFalse(os.path.exists(new_path))

    def test_delete_needs_confirmation_and_removes_related_data(self):
        from visits.models import VisitRequest
        p = make_prisoner()
        VisitRequest.objects.create(prisoner=p, visitor_name='V', visitor_phone='+1 555 111 2222', relationship='Friend',
                                    requested_date=self.today, requested_time='10:00', purpose='Hi')
        page = self.client.get(reverse('prisoners:delete', args=[p.pk]))            # GET only asks
        self.assertContains(page, 'Are you sure you want to delete this prisoner?')
        self.assertEqual(Prisoner.objects.count(), 1)
        response = self.client.post(reverse('prisoners:delete', args=[p.pk]))       # POST deletes
        self.assertRedirects(response, reverse('prisoners:list'))
        self.assertEqual(Prisoner.objects.count(), 0)
        self.assertEqual(VisitRequest.objects.count(), 0)

    def test_detail_page_shows_information(self):
        p = make_prisoner(notes='Quiet and polite')
        page = self.client.get(reverse('prisoners:detail', args=[p.pk]))
        for text in ['John Doe', 'P001', 'Theft', 'Block A - Cell 01', 'Quiet and polite', 'Jane Doe']:
            self.assertContains(page, text)
        self.assertEqual(self.client.get(reverse('prisoners:detail', args=[9999])).status_code, 404)


class PrisonerSearchTests(AdminTestCase):
    def setUp(self):
        super().setUp()
        make_prisoner(first_name='John', last_name='Doe', gender='M', offence='Theft', cell_block='Block A - Cell 01')
        make_prisoner(first_name='Emily', last_name='Davis', gender='F', offence='Fraud', cell_block='Block B - Cell 02')
        make_prisoner(first_name='David', last_name='Wilson', gender='M', offence='Assault', cell_block='Block B - Cell 02',
                      status='TRANSFERRED')

    def names(self, **params):
        response = self.client.get(reverse('prisoners:list'), params)
        return sorted(p.first_name for p in response.context['page_obj'])

    def test_search_by_id(self):
        self.assertEqual(self.names(q='P002'), ['Emily'])

    def test_search_by_name_case_insensitive_and_full_name(self):
        self.assertEqual(self.names(q='dav'), ['David', 'Emily'])
        self.assertEqual(self.names(q='john doe'), ['John'])

    def test_filters(self):
        self.assertEqual(self.names(gender='F'), ['Emily'])
        self.assertEqual(self.names(status='TRANSFERRED'), ['David'])
        self.assertEqual(self.names(offence='Theft'), ['John'])
        self.assertEqual(self.names(cell_block='Block B - Cell 02'), ['David', 'Emily'])
        self.assertEqual(self.names(cell_block='Block B - Cell 02', gender='M'), ['David'])

    def test_no_results_message(self):
        self.assertContains(self.client.get(reverse('prisoners:list'), {'q': 'zzz'}), 'No prisoners match your search')


class PrisonerPaginationTests(AdminTestCase):
    def setUp(self):
        super().setUp()
        for i in range(25):
            make_prisoner(first_name=f'Name{i:02d}')

    def test_ten_per_page(self):
        response = self.client.get(reverse('prisoners:list'))
        self.assertEqual(len(response.context['page_obj']), 10)
        self.assertEqual(response.context['page_obj'].paginator.num_pages, 3)
        self.assertEqual(len(self.client.get(reverse('prisoners:list'), {'page': 3}).context['page_obj']), 5)

    def test_page_links_keep_search(self):
        response = self.client.get(reverse('prisoners:list'), {'q': 'Name', 'page': 2})
        self.assertContains(response, 'q=Name&amp;page=3')
        self.assertContains(response, 'Previous')

    def test_invalid_page_does_not_crash(self):
        self.assertEqual(self.client.get(reverse('prisoners:list'), {'page': 'abc'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('prisoners:list'), {'page': 99}).status_code, 200)

    def test_elided_page_range_like_the_design(self):
        for i in range(25, 100):
            make_prisoner(first_name=f'Name{i:02d}')
        response = self.client.get(reverse('prisoners:list'))
        shown = [str(n) for n in response.context['page_range']]
        self.assertEqual(shown, ['1', '2', '3', '…', '8', '9', '10'])
