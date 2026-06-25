from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from .models import Product
from .serializers import ProductSerializer, ProductCreateSerializer
from .search import search_products


class ProductSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response({'error': 'Query parameter "q" is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            limit = int(request.query_params.get('limit', 20))
            limit = max(1, min(limit, 100))
        except ValueError:
            limit = 20

        category_filter = request.query_params.get('category_filter', None)

        # Pagination
        try:
            page = int(request.query_params.get('page', 1))
            page = max(1, page)
        except ValueError:
            page = 1

        ranked, total = search_products(query, limit=limit * page, category_filter=category_filter)

        start = (page - 1) * limit
        page_results = ranked[start:start + limit]

        results = []
        for item in page_results:
            p = item['product']
            results.append({
                'id': p.id,
                'product_name': p.product_name,
                'category': p.category,
                'tags': p.tags,
                'relevance_score': item['score'],
                'rank_reason': item['reason'],
            })

        return Response({
            'query': query,
            'total_results': total,
            'page': page,
            'limit': limit,
            'results': results,
        })


class ProductDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = ProductSerializer(product)
        return Response(serializer.data)


class ProductByCategoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, category):
        products = Product.objects.filter(category__iexact=category)
        if not products.exists():
            return Response({'error': 'No products found for this category.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = ProductSerializer(products, many=True)
        return Response({
            'category': category,
            'count': products.count(),
            'results': serializer.data,
        })


class ProductCreateView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        product = serializer.save()
        return Response(ProductSerializer(product).data, status=status.HTTP_201_CREATED)
