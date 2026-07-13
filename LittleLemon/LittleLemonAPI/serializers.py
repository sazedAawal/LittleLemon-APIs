from rest_framework import serializers
from .models import MenuItem
from decimal import Decimal
from .models import Category, MenuItem, Cart, Order, OrderItem


#Test------
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            'id',
            'slug',
            'title',
        ]

class MenuItemSerializer(serializers.ModelSerializer):
    stock = serializers.IntegerField(source='inventory')
    price_after_tax = serializers.SerializerMethodField(method_name='calculate_tax')
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source='category', 
        write_only=True
    )
    class Meta:
        model = MenuItem
        fields = ['id', 
                  'title', 
                  'price',
                  'stock', 
                  'price_after_tax',
                  'category',
                  'category_id',
                  'featured',
                  ]
        extra_kwargs = {'price': {'min_value': 2},
                        'stock':{'source':'inventory', 'min_value': 0},
                        }
    def calculate_tax(self, product:MenuItem):
        return product.price * Decimal(1.1)

class CartSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True, default=serializers.CurrentUserDefault())
    menuitem_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Cart
        fields = [
            'id',
            'user',
            'menuitem',
            'menuitem_id',
            'quantity',
            'unit_price',
            'price',
        ]
        read_only_fields = ['unit_price', 'price']

class OrderItemSerializer(serializers.ModelSerializer):
    menuitem = MenuItemSerializer(read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            'id', 
            'menuitem', 
            'quantity', 
            'unit_price', 
            'price',
        ]

class OrderSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    order_items = OrderItemSerializer(many=True, read_only=True, source='orderitem_set')
    
    class Meta:
        model = Order
        fields = [
            'id', 
            'user', 
            'delivery_crew', 
            'status', 
            'total', 
            'date', 
            'order_items',
        ]