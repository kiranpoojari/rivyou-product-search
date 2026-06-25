import csv
import os
from django.core.management.base import BaseCommand
from products.models import Product


class Command(BaseCommand):
    help = 'Load products from products_data.csv into the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='products_data.csv',
            help='Path to the CSV file',
        )

    def handle(self, *args, **options):
        filepath = options['file']

        if not os.path.exists(filepath):
            self.stderr.write(self.style.ERROR(f'File not found: {filepath}'))
            return

        Product.objects.all().delete()
        self.stdout.write('Cleared existing products.')

        count = 0
        with open(filepath, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            batch = []

            for row in reader:
                tags_raw = row.get('tags', '')
                tags = [t.strip() for t in tags_raw.split(',') if t.strip()]

                product = Product(
                    id=int(row['id']),
                    product_name=row['product_name'].strip(),
                    product_description=row['product_description'].strip(),
                    category=row['category'].strip(),
                    tags=tags,
                )
                batch.append(product)
                count += 1

                if len(batch) >= 100:
                    Product.objects.bulk_create(batch, ignore_conflicts=True)
                    batch = []

            if batch:
                Product.objects.bulk_create(batch, ignore_conflicts=True)

        self.stdout.write(self.style.SUCCESS(f'Loaded {count} products successfully.'))
