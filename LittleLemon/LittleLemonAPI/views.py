from .models import Category, MenuItem, Cart, Order, OrderItem
from .serializers import CategorySerializer, MenuItemSerializer, CartSerializer, OrderSerializer
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator, EmptyPage
from django.contrib.auth.models import User, Group
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from datetime import date


@api_view(['GET','POST'])
def menu_items(request):
    if request.method == 'GET':
        items = MenuItem.objects.select_related('category').all()
        category_name = request.query_params.get('category')
        to_price = request.query_params.get('to_price')
        search = request.query_params.get('search')
        ordering = request.query_params.get('ordering')

    
        if category_name:
            items = items.filter(category__title=category_name) 
        if to_price:
            items = items.filter(price__lte=to_price)
        if search:
            items = items.filter(title__icontains=search)
        if ordering:
            ordering_fields = ordering.split(',')
            items = items.order_by(*ordering_fields)
        
        perpage = request.query_params.get('perpage',default=2)
        page = request.query_params.get('page',default=1)
        paginator = Paginator(items,per_page=perpage)
        try:
            items = paginator.page(number=page)
        except EmptyPage:
            items = []
            
        serialized_item = MenuItemSerializer(items, many=True)
        return Response(serialized_item.data)

    if request.method == 'POST':
        if not request.user.is_staff:
            return Response({'message': 'You are not authorized'}, status.HTTP_403_FORBIDDEN)
        serialized_item = MenuItemSerializer(data=request.data)
        serialized_item.is_valid(raise_exception=True)
        serialized_item.save()
        return Response(serialized_item.data, status.HTTP_201_CREATED)


@api_view(['GET','PATCH'])
@permission_classes([IsAuthenticated])
def single_item(request, id):
    item = get_object_or_404(MenuItem, pk=id)
    if request.method == 'GET':
        serialized_item = MenuItemSerializer(item)
        return Response(serialized_item.data)
    elif request.method == 'PATCH':
        if not request.user.groups.filter(name='Manager').exists():
            return Response({'message':'You are not authorized'}, status.HTTP_403_FORBIDDEN)
        serialized_item = MenuItemSerializer(item, data=request.data, partial=True)
        serialized_item.is_valid(raise_exception=True)
        serialized_item.save()
        return Response(serialized_item.data)


@api_view(['GET','POST','DELETE'])
@permission_classes([IsAdminUser])
def managers(request):
    if request.method == 'GET':
        managers = Group.objects.get(name='Manager')
        usernames = list(managers.user_set.values_list('username',flat=True))
        return Response({'managers':usernames})
    username = request.data.get('username')
    if not username:
        return Response({'message': 'username is required'}, status=status.HTTP_400_BAD_REQUEST)

    user = get_object_or_404(User, username=username)
    managers = Group.objects.get(name='Manager')
    
    if request.method == 'POST':
        managers.user_set.add(user)
        return Response({'message':'ok'}, status.HTTP_201_CREATED)
    elif request.method == 'DELETE':
        managers.user_set.remove(user)
        return Response({'message':'ok'})

@api_view(['GET','POST'])
def categories(request):
    if request.method == 'GET':
        items = Category.objects.all()
        serialized_item = CategorySerializer(items, many=True)
        return Response(serialized_item.data)
    
    elif request.method == 'POST':
        if not request.user.is_staff:
            return Response({'message':'You are not authorized'}, status.HTTP_403_FORBIDDEN)
        serialized_item = CategorySerializer(data=request.data)
        serialized_item.is_valid(raise_exception=True)
        serialized_item.save()
        return Response(serialized_item.data, status.HTTP_201_CREATED)

@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def delivery_crew(request):
    if not (request.user.groups.filter(name='Manager').exists() or request.user.is_staff):
        return Response({'message': 'You are not authorized'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        group = Group.objects.get(name='Delivery Crew')
        usernames = list(group.user_set.values_list('username', flat=True))
        return Response({'delivery_crew': usernames})

    username = request.data.get('username')
    if not username:
        return Response({'message': 'username is required'}, status=status.HTTP_400_BAD_REQUEST)

    user = get_object_or_404(User, username=username)
    group = Group.objects.get(name='Delivery Crew')

    if request.method == 'POST':
        group.user_set.add(user)
        return Response({'message': 'ok'}, status=status.HTTP_201_CREATED)
    elif request.method == 'DELETE':
        group.user_set.remove(user)
        return Response({'message': 'ok'})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def orders(request):
    if request.method == 'GET':
        if request.user.groups.filter(name='Manager').exists() or request.user.is_staff:
            items = Order.objects.all()
        elif request.user.groups.filter(name='Delivery Crew').exists():
            items = Order.objects.filter(delivery_crew=request.user)
        else:
            items = Order.objects.filter(user=request.user)
        serialized_item = OrderSerializer(items, many=True)
        return Response(serialized_item.data)

    elif request.method == 'POST':
        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            return Response({'message': 'cart is empty'}, status=status.HTTP_400_BAD_REQUEST)

        total = sum(item.price for item in cart_items)
        order = Order.objects.create(user=request.user, status=False, total=total, date=date.today())

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                menuitem=item.menuitem,
                quantity=item.quantity,
                unit_price=item.unit_price,
                price=item.price,
            )
        cart_items.delete()

        serialized_item = OrderSerializer(order)
        return Response(serialized_item.data, status=status.HTTP_201_CREATED)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def single_order(request, id):
    order = get_object_or_404(Order, pk=id)
    is_manager = request.user.groups.filter(name='Manager').exists() or request.user.is_staff
    is_delivery_crew = request.user.groups.filter(name='Delivery Crew').exists()

    if is_manager:
        delivery_crew_id = request.data.get('delivery_crew_id')
        status_value = request.data.get('status')
        if delivery_crew_id is not None:
            order.delivery_crew = get_object_or_404(User, pk=delivery_crew_id)
        if status_value is not None:
            order.status = status_value
        order.save()
        return Response(OrderSerializer(order).data)

    elif is_delivery_crew:
        if order.delivery_crew != request.user:
            return Response({'message': 'You are not authorized'}, status=status.HTTP_403_FORBIDDEN)
        status_value = request.data.get('status')
        if status_value is None:
            return Response({'message': 'status is required'}, status=status.HTTP_400_BAD_REQUEST)
        order.status = status_value
        order.save()
        return Response(OrderSerializer(order).data)

    else:
        return Response({'message': 'You are not authorized'}, status=status.HTTP_403_FORBIDDEN) 
    
  
@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def cart(request):
    if request.method == 'GET':
        items = Cart.objects.filter(user=request.user)
        serialized_item = CartSerializer(items, many=True)
        return Response(serialized_item.data)

    elif request.method == 'POST':
        menuitem_id = request.data.get('menuitem_id')
        quantity = request.data.get('quantity')
        if not menuitem_id or not quantity:
            return Response({'message': 'menuitem_id and quantity are required'}, status=status.HTTP_400_BAD_REQUEST)

        menuitem = get_object_or_404(MenuItem, pk=menuitem_id)
        unit_price = menuitem.price
        price = unit_price * int(quantity)

        cart_item, created = Cart.objects.get_or_create(
            user = request.user,
            menuitem = menuitem,
            defaults = {'quantity': quantity, 'unit_price': unit_price, 'price': price}
        )
        if not created:
            cart_item.quantity = quantity
            cart_item.unit_price = unit_price
            cart_item.price = price
            cart_item.save()

        serialized_item = CartSerializer(cart_item)
        return Response(serialized_item.data, status=status.HTTP_201_CREATED)

    elif request.method == 'DELETE':
        Cart.objects.filter(user=request.user).delete()
        return Response({'message': 'cart cleared'})