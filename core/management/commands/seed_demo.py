"""
Fill the database with sample data for demos:

    python manage.py seed_demo

Creates an administrator (admin / admin12345 unless you choose otherwise),
about 34 prisoners with generated photos, and sample visits, medical
requests, complaints and duty schedules. Safe to run once; use --force to
delete the existing sample records and start again.
"""
import random
from datetime import timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw

from complaints.models import Complaint
from duties.models import DutySchedule
from medical.models import MedicalRequest
from prisoners.models import Prisoner
from visits.models import VisitRequest

MALE = ['John', 'David', 'Michael', 'Daniel', 'James', 'Robert', 'Samuel', 'Peter', 'Adam', 'Kevin', 'Brian', 'Omar', 'Rahul', 'Carlos']
FEMALE = ['Emily', 'Anna', 'Sarah', 'Olivia', 'Grace', 'Maria', 'Sophia', 'Laura', 'Priya', 'Hannah', 'Nina', 'Chloe']
LAST = ['Doe', 'Smith', 'Davis', 'Wilson', 'Martinez', 'Johnson', 'Brown', 'Taylor', 'Anderson', 'Thomas', 'Moore', 'Clark', 'Lewis', 'Walker', 'Hall', 'Young', 'King', 'Wright']
OFFENCES = ['Armed Robbery', 'Theft', 'Drug Possession', 'Assault', 'Embezzlement', 'Fraud', 'Burglary', 'Vandalism', 'Forgery', 'Arson']
BLOCKS = ['Block A - Cell 01', 'Block A - Cell 02', 'Block A - Cell 03', 'Block B - Cell 01', 'Block B - Cell 02', 'Block B - Cell 03', 'Block C - Cell 01', 'Block C - Cell 02']
STAFF_BY_DUTY = {
    'Guard duty': ['Officer R. Sharma', 'Officer L. Brooks', 'Officer T. Nguyen'],
    'Patrol': ['Officer M. Rossi', 'Officer K. Adams', 'Officer L. Brooks'],
    'Visitation supervision': ['Officer T. Nguyen', 'Officer K. Adams'],
    'Medical duty': ['Dr. E. Carter', 'Nurse P. Lopez'],
    'Kitchen supervision': ['Chef D. Patel', 'Officer R. Sharma'],
    'Escort': ['Officer M. Rossi', 'Officer R. Sharma'],
}
COLORS = [(214, 228, 250), (222, 240, 228), (250, 234, 210), (236, 226, 250), (250, 224, 224), (222, 234, 240)]


def make_photo(seed):
    """Draw a simple person silhouette so the sample records have photos."""
    rnd = random.Random(seed)
    img = Image.new('RGB', (320, 320), rnd.choice(COLORS))
    d = ImageDraw.Draw(img)
    tone = (120 + rnd.randint(0, 40), 140 + rnd.randint(0, 30), 175 + rnd.randint(0, 30))
    d.ellipse((110, 60, 210, 165), fill=tone)          # head
    d.ellipse((50, 190, 270, 420), fill=tone)          # shoulders
    buf = BytesIO()
    img.save(buf, 'JPEG', quality=85)
    return buf.getvalue()


class Command(BaseCommand):
    help = 'Create sample data for demonstration.'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Delete existing records first.')
        parser.add_argument('--username', default='admin')
        parser.add_argument('--password', default='admin12345')

    def handle(self, *args, **opts):
        if Prisoner.objects.exists() and not opts['force']:
            self.stdout.write(self.style.WARNING('Data already exists. Use --force to recreate it.'))
            return
        if opts['force']:
            for model in (Complaint, MedicalRequest, VisitRequest, DutySchedule, Prisoner):
                for obj in model.objects.all():
                    obj.delete()          # .delete() per object also removes photo files

        rnd = random.Random(42)
        today = timezone.localdate()
        now = timezone.now()

        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=opts['username'],
            defaults={'is_staff': True, 'is_superuser': True, 'first_name': 'Site', 'last_name': 'Administrator'})
        if created:
            user.set_password(opts['password'])
            user.save()

        prisoners = []
        for i in range(34):
            female = rnd.random() < 0.4
            first = rnd.choice(FEMALE if female else MALE)
            last = rnd.choice(LAST)
            # Anyone who is still serving (not released) has a sentence that ends in the future.
            start = today - timedelta(days=rnd.randint(120, 365 * 4))
            end = today + timedelta(days=rnd.randint(150, 365 * 8))
            status = rnd.choices(['ACTIVE', 'RELEASED', 'TRANSFERRED', 'PAROLE'], [24, 6, 2, 2])[0]
            release = None
            if status == 'RELEASED':
                end = today - timedelta(days=rnd.randint(30, 400))
                start = end - timedelta(days=365 * rnd.randint(1, 4))
                release = end
            p = Prisoner(
                first_name=first, last_name=last,
                date_of_birth=today - timedelta(days=365 * rnd.randint(21, 58) + rnd.randint(0, 364)),
                gender='F' if female else 'M',
                address=f'{rnd.randint(10, 999)} {rnd.choice(["Maple", "Oak", "Cedar", "River", "Hill"])} Street, Springfield',
                phone_number=f'+1 555 {rnd.randint(100, 999)} {rnd.randint(1000, 9999)}',
                emergency_contact_name=f'{rnd.choice(FEMALE + MALE)} {last}',
                emergency_contact_phone=f'+1 555 {rnd.randint(100, 999)} {rnd.randint(1000, 9999)}',
                offence=rnd.choice(OFFENCES), sentence_start=start, sentence_end=end,
                status=status, cell_block=rnd.choice(BLOCKS),
                admission_date=start, release_date=release,
                notes=rnd.choice(['', '', 'Good behaviour. Works in the library.', 'Requires regular medication.', 'Attends education programme.']),
            )
            p.save()
            p.photo.save(f'sample_{i}.jpg', ContentFile(make_photo(i)), save=True)
            Prisoner.objects.filter(pk=p.pk).update(created_at=now - timedelta(hours=rnd.randint(1, 240)))
            prisoners.append(p)

        active = [p for p in prisoners if p.status == 'ACTIVE']
        relationships = [r for r, _ in VisitRequest.Relationship.choices]

        for _ in range(16):
            status = rnd.choices(['PENDING', 'APPROVED', 'REJECTED', 'COMPLETED'], [8, 4, 2, 2])[0]
            v = VisitRequest.objects.create(
                prisoner=rnd.choice(active), visitor_name=f'{rnd.choice(FEMALE + MALE)} {rnd.choice(LAST)}',
                visitor_phone=f'+1 555 {rnd.randint(100, 999)} {rnd.randint(1000, 9999)}',
                relationship=rnd.choice(relationships),
                requested_date=today + timedelta(days=rnd.randint(-5, 14)),
                requested_time=f'{rnd.choice([9, 10, 11, 14, 15, 16])}:00',
                purpose=rnd.choice(['Family visit', 'Legal consultation', 'Birthday visit', 'Bring documents', 'Regular check-in']),
                status=status, admin_notes='Identity checked at the gate.' if status == 'APPROVED' else '')
            VisitRequest.objects.filter(pk=v.pk).update(created_at=now - timedelta(hours=rnd.randint(1, 200)))

        issues = ['Persistent headache', 'Toothache', 'Back pain', 'Asthma inhaler refill', 'Skin rash', 'Blood pressure check', 'Sleep problems', 'Eye irritation']
        for _ in range(12):
            m = MedicalRequest.objects.create(
                prisoner=rnd.choice(active), request_date=today - timedelta(days=rnd.randint(0, 20)),
                medical_issue=rnd.choice(issues), priority=rnd.choice(['LOW', 'MEDIUM', 'MEDIUM', 'HIGH', 'EMERGENCY']),
                assigned_staff=rnd.choice(['', 'Dr. E. Carter', 'Nurse P. Lopez']),
                status=rnd.choices(['PENDING', 'IN_PROGRESS', 'COMPLETED'], [6, 3, 3])[0],
                notes=rnd.choice(['', 'Follow-up in one week.', 'Allergic to penicillin.']))
            MedicalRequest.objects.filter(pk=m.pk).update(created_at=now - timedelta(hours=rnd.randint(1, 220)))

        texts = {
            'Food': 'The evening meals have been served cold for the past week.',
            'Health': 'I asked to see a doctor three days ago and have not been seen.',
            'Facilities': 'The shower in our block has no hot water.',
            'Staff conduct': 'A guard spoke to me disrespectfully during the morning count.',
            'Safety': 'The lock on the cell door does not close properly.',
            'Visitation': 'My visit was cut short without any explanation.',
            'Legal': 'I need access to the law library to prepare for my appeal.',
        }
        for _ in range(11):
            kind = rnd.choice(list(texts))
            status = rnd.choices(['PENDING', 'UNDER_REVIEW', 'RESOLVED', 'REJECTED'], [5, 3, 3, 1])[0]
            c = Complaint.objects.create(
                prisoner=rnd.choice(active), complaint_type=kind, description=texts[kind],
                date_submitted=today - timedelta(days=rnd.randint(0, 25)), status=status,
                admin_response='Thank you. The matter has been reviewed and action was taken.' if status in ('RESOLVED', 'REJECTED') else '')
            Complaint.objects.filter(pk=c.pk).update(created_at=now - timedelta(hours=rnd.randint(1, 230)))

        monday = today - timedelta(days=today.weekday())
        shifts = [('Guard duty', '06:00', '14:00', 'Main Gate'), ('Patrol', '14:00', '22:00', 'Block A'),
                  ('Patrol', '22:00', '06:00', 'Perimeter'), ('Visitation supervision', '09:00', '15:00', 'Visitor Hall'),
                  ('Medical duty', '08:00', '16:00', 'Infirmary'), ('Kitchen supervision', '05:00', '13:00', 'Kitchen'),
                  ('Escort', '10:00', '12:00', 'Court Transport')]
        for offset in range(-7, 21):
            day = monday + timedelta(days=offset)
            for duty_type, s, e, place in rnd.sample(shifts, rnd.randint(2, 4)):
                DutySchedule.objects.create(staff_name=rnd.choice(STAFF_BY_DUTY[duty_type]), duty_type=duty_type, date=day,
                                            start_time=s, end_time=e, location=place)

        self.stdout.write(self.style.SUCCESS(
            f'Sample data created: {len(prisoners)} prisoners, visits, medical requests, complaints and duties.'))
        if created:
            self.stdout.write(self.style.SUCCESS(
                f'Administrator created -> username: {opts["username"]}   password: {opts["password"]}  (change it!)'))
