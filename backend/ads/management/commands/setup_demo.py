from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from ads.models import AdJob

class Command(BaseCommand):
    help = 'Create demo user and sample advertisement job'

    def handle(self, *args, **options):
        # Create demo user
        username = 'demo'
        password = 'demo123'
        
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(
                username=username,
                email='demo@glocalad.com',
                password=password,
                first_name='Demo',
                last_name='User'
            )
            self.stdout.write(
                self.style.SUCCESS(f'Created demo user: {username}/{password}')
            )
        else:
            user = User.objects.get(username=username)
            self.stdout.write(
                self.style.WARNING(f'Demo user {username} already exists')
            )
        
        # Create sample job
        if not AdJob.objects.filter(user=user).exists():
            job = AdJob.objects.create(
                user=user,
                product_name='Eco Water Bottle',
                product_description='Sustainable water bottle made from 100% recycled materials. BPA-free, keeps drinks cold for 24 hours. Perfect for eco-conscious consumers who want to reduce plastic waste while staying hydrated.',
                target_culture='American',
                target_platform='tiktok',
                status='pending'
            )
            self.stdout.write(
                self.style.SUCCESS(f'Created sample job: {job.product_name}')
            )
        else:
            self.stdout.write(
                self.style.WARNING('Sample job already exists')
            )
        
        self.stdout.write(
            self.style.SUCCESS('Demo setup complete! You can now login with demo/demo123')
        )
