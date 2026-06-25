from django.db import models


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Smartphones', 'Smartphones'),
        ('Chargers', 'Chargers'),
        ('Back Covers', 'Back Covers'),
    ]

    product_name = models.CharField(max_length=255, db_index=True)
    product_description = models.TextField()
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES, db_index=True)
    tags = models.JSONField(default=list)

    class Meta:
        indexes = [
            models.Index(fields=['category']),
        ]

    def __str__(self):
        return self.product_name
