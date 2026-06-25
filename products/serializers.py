from rest_framework import serializers
from .models import Product

#Serializer for Product model
class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'product_name', 'product_description', 'category', 'tags']

# Serializer for search results with additional fields for relevance score and rank reason
class ProductSearchResultSerializer(serializers.ModelSerializer):
    relevance_score = serializers.FloatField(read_only=True)
    rank_reason = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'product_name', 'category', 'tags', 'relevance_score', 'rank_reason']

# Serializer for creating a new product with validation for tags
class ProductCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['product_name', 'product_description', 'category', 'tags']

    def validate_tags(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Tags must be a list.")
        return [str(t).strip().lower() for t in value]
