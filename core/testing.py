"""Helpers shared by the test files."""
import shutil
import tempfile
from datetime import date, timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image

from prisoners.models import Prisoner

TEMP_MEDIA = tempfile.mkdtemp(prefix='pms_test_media_')


def make_image(name='photo.png', fmt='PNG', size=(60, 60)):
    buf = BytesIO()
    Image.new('RGB', size, (10, 120, 200)).save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type=f'image/{fmt.lower()}')


def make_prisoner(**overrides):
    data = dict(
        first_name='John', last_name='Doe', date_of_birth=date(1990, 5, 20), gender='M',
        emergency_contact_name='Jane Doe', emergency_contact_phone='+1 555 123 4567',
        offence='Theft', sentence_start=date(2023, 1, 1), sentence_end=date(2030, 1, 1),
        cell_block='Block A - Cell 01')
    data.update(overrides)
    return Prisoner.objects.create(**data)


def prisoner_form_data(**overrides):
    data = {
        'prisoner_id': '', 'first_name': 'Anna', 'last_name': 'Lee', 'date_of_birth': '1992-03-04', 'gender': 'F',
        'address': '1 Main St', 'phone_number': '+1 555 000 1111',
        'emergency_contact_name': 'Tom Lee', 'emergency_contact_phone': '+1 555 000 2222',
        'offence': 'Fraud', 'sentence_start': '2024-01-01', 'sentence_end': '2029-01-01',
        'status': 'ACTIVE', 'cell_block': 'Block B - Cell 02', 'admission_date': '2024-01-01',
        'release_date': '', 'notes': '',
    }
    data.update(overrides)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class AdminTestCase(TestCase):
    """A test case where an administrator is already signed in as self.client."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.admin = get_user_model().objects.create_user('boss', password='pass12345', is_staff=True, first_name='Ada')
        self.client.force_login(self.admin)
        self.today = date.today()
        self.anon = Client()
