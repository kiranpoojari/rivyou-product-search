from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from .models import Product
from .search import search_products

User = get_user_model()


def make_product(name, category, tags, desc='A product.', pid=None):
    kwargs = dict(product_name=name, category=category, tags=tags, product_description=desc)
    if pid:
        kwargs['id'] = pid
    return Product.objects.create(**kwargs)


class SearchRankingTest(TestCase):
    def setUp(self):
        self.phone = make_product('iPhone 15', 'Smartphones', ['5g', 'camera'])
        self.galaxy = make_product('Samsung Galaxy', 'Smartphones', ['5g', 'performance'])
        self.charger_tagged = make_product('USB-C Charger', 'Chargers', ['fast-charging', 'smartphone'])
        self.charger_clean = make_product('GaN Charger', 'Chargers', ['gan', 'portable'])
        self.cover_tagged = make_product('Leather Cover', 'Back Covers', ['slim', 'smartphone'])

    def test_smartphones_returned_before_chargers(self):
        results, total = search_products('smartphone', limit=20)
        ids = [r['product'].id for r in results]

        phone_idx = ids.index(self.phone.id)
        charger_idx = ids.index(self.charger_tagged.id)
        self.assertLess(phone_idx, charger_idx, "Actual smartphones must rank before tagged chargers")

    def test_tier1_score_above_tier2(self):
        results, _ = search_products('smartphone', limit=20)
        tier1 = [r for r in results if r['reason'] == 'Category match']
        tier2 = [r for r in results if 'Tag match' in r['reason']]

        if tier1 and tier2:
            self.assertGreater(tier1[-1]['score'], tier2[0]['score'] - 0.01)

    def test_unrelated_charger_not_in_smartphone_results(self):
        results, _ = search_products('smartphone', limit=50)
        ids = [r['product'].id for r in results]
        self.assertNotIn(self.charger_clean.id, ids)

    def test_category_filter(self):
        results, total = search_products('charger', limit=20, category_filter='Chargers')
        for r in results:
            self.assertEqual(r['product'].category, 'Chargers')

    def test_empty_query_returns_empty(self):
        results, total = search_products('', limit=20)
        self.assertEqual(results, [])
        self.assertEqual(total, 0)

    def test_limit_respected(self):
        results, total = search_products('smartphone', limit=5)
        self.assertLessEqual(len(results), 5)

    def test_case_insensitive(self):
        r1, _ = search_products('SMARTPHONE', limit=5)
        r2, _ = search_products('smartphone', limit=5)
        self.assertEqual(
            [r['product'].id for r in r1],
            [r['product'].id for r in r2],
        )

    def test_partial_match(self):
        results, _ = search_products('phone', limit=20)
        categories = [r['product'].category for r in results]
        self.assertIn('Smartphones', categories)


class AuthTest(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register(self):
        res = self.client.post('/api/auth/register', {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'securepass123',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', res.data)

    def test_register_duplicate_username(self):
        User.objects.create_user(username='dup', email='dup@e.com', password='pass1234')
        res = self.client.post('/api/auth/register', {
            'username': 'dup',
            'email': 'other@e.com',
            'password': 'pass1234',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_valid(self):
        User.objects.create_user(username='loginuser', email='l@e.com', password='pass1234')
        res = self.client.post('/api/auth/login', {
            'username': 'loginuser',
            'password': 'pass1234',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('token', res.data)

    def test_login_invalid(self):
        res = self.client.post('/api/auth/login', {
            'username': 'nobody',
            'password': 'wrongpass',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_protected_endpoint_without_token(self):
        res = self.client.get('/api/products/search?q=smartphone')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_protected_endpoint_with_token(self):
        User.objects.create_user(username='authuser', email='au@e.com', password='pass1234')
        login_res = self.client.post('/api/auth/login', {
            'username': 'authuser',
            'password': 'pass1234',
        }, format='json')
        token = login_res.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        res = self.client.get('/api/products/search?q=smartphone')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
