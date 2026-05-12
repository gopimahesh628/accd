from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Q
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST
from datetime import timedelta
import json
import re

from .models import Profile, Cart, CartItem, Product, SwapOffer, Donation, Message, SwapMessage
from .forms import UserProfileForm

def jeevan(request):
    return render(request, 'jeevan.html')

def home(request):
    products = Product.objects.all().order_by('-posted_at')
    search_query = request.GET.get('q', '').strip()
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(tags__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    paginator = Paginator(products, 4)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'home.html', {
        'products': page_obj,
        'search_query': search_query,
    })

@login_required
def account(request):
    profile = request.user.profile
    products = Product.objects.filter(Q(owner=request.user) | Q(seller=request.user)).distinct()
    products_with_chats = []
    for product in products:
        chat_messages = Message.objects.filter(product=product).order_by('sent_at')
        products_with_chats.append({
            'id': product.id,
            'name': product.name,
            'chat_messages': chat_messages,
        })
    my_swap_offers = SwapOffer.objects.filter(user=request.user).prefetch_related('swap_messages').order_by('-posted_at')

    # --- Profile update logic ---
    if request.method == "POST" and 'full_name' in request.POST:
        full_name = request.POST.get('full_name', '').strip()
        first_name, *last_name = full_name.split(' ', 1)
        request.user.first_name = first_name
        request.user.last_name = last_name[0] if last_name else ''
        request.user.email = request.POST.get('email', '')
        request.user.save()
        profile.mobile_number = request.POST.get('mobile_number', '')
        profile.aadhaar_number = request.POST.get('aadhaar_number', '')
        profile.address = request.POST.get('address', '')
        profile.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('account')

    # --- Swap offer creation/editing ---
    if request.method == "POST" and 'swap_form_submit' in request.POST:
        edit_id = request.POST.get('edit_swap_id')
        if edit_id:
            offer = get_object_or_404(SwapOffer, id=edit_id, user=request.user)
            offer.your_item = request.POST.get('yourItem')
            offer.desired_item = request.POST.get('desiredItem')
            offer.description = request.POST.get('description')
            offer.condition = request.POST.get('condition')
            if request.FILES.get('image'):
                offer.image = request.FILES['image']
            offer.location = request.POST.get('location')
            offer.contact = request.POST.get('contact')
            offer.tags = request.POST.get('tags', '')
            offer.save()
            messages.success(request, "Swap offer updated successfully!")
            return redirect('account')
        else:
            your_item = request.POST.get('yourItem')
            desired_item = request.POST.get('desiredItem')
            description = request.POST.get('description')
            condition = request.POST.get('condition')
            image = request.FILES.get('image')
            location = request.POST.get('location')
            contact = request.POST.get('contact')
            tags = request.POST.get('tags', '')
            if your_item and desired_item and description and condition and image and location and contact:
                SwapOffer.objects.create(
                    user=request.user,
                    your_item=your_item,
                    desired_item=desired_item,
                    description=description,
                    condition=condition,
                    image=image,
                    location=location,
                    contact=contact,
                    tags=tags
                )
                messages.success(request, "Swap offer created successfully!")
                return redirect('account')
            else:
                messages.error(request, "All fields are required to add a swap offer.")

    return render(request, 'account.html', {
        'user': request.user,
        'profile': profile,
        'products_with_chats': products_with_chats,
        'my_swap_offers': my_swap_offers,
    })

@login_required
def cart(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = cart.items.select_related('product').all()
    valid_items = [item for item in items if hasattr(item, 'product')]
    if request.method == "POST":
        if "clear_cart" in request.POST:
            cart.items.all().delete()
            return redirect("cart")
    cart_total = sum(item.product.price * item.quantity for item in valid_items)
    return render(request, "cart.html", {"items": valid_items, "cart_total": cart_total})

def login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            messages.success(request, 'Logged in successfully!')
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'login.html')

def signup(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        password_confirm = request.POST['password_confirm']
        if password != password_confirm:
            messages.error(request, "Passwords do not match!")
            return render(request, 'signup.html')
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists!")
            return render(request, 'signup.html')
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists!")
            return render(request, 'signup.html')
        user = User.objects.create_user(username=username, email=email, password=password)
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.save()
        profile = Profile.objects.get(user=user)
        profile.mobile_number = request.POST.get('mobile_number', '')
        profile.aadhaar_number = request.POST.get('aadhaar_number', '')
        profile.address = request.POST.get('address', '')
        profile.save()
        messages.success(request, "Account created successfully! Please log in.")
        return redirect('login')
    return render(request, 'signup.html')

@login_required
def add_to_cart(request, product_id):
    cart = request.user.cart
    product = get_object_or_404(Product, id=product_id)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    messages.success(request, f'{product.name} added to cart!')
    return redirect("cart")

@login_required
def remove_from_cart(request, product_id):
    cart = request.user.cart
    product = get_object_or_404(Product, id=product_id)
    try:
        item = CartItem.objects.get(cart=cart, product=product)
        item.delete()
        messages.success(request, f'{product.name} removed from cart.')
    except CartItem.DoesNotExist:
        messages.error(request, "Item not found in cart.")
    return redirect('cart')

@login_required
def sync_cart(request):
    if request.method == "POST":
        cart = request.user.cart
        data = json.loads(request.body)
        for item_data in data.get('items', []):
            product_id = item_data.get('product_id')
            quantity = item_data.get('quantity', 1)
            product = get_object_or_404(Product, id=product_id)
            cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
            cart_item.quantity = quantity
            cart_item.save()
        return JsonResponse({'message': 'Cart synced successfully!'})
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
def sell(request):
    edit_product = None
    if request.method == 'POST':
        edit_id = request.POST.get('edit_product_id')
        if edit_id:
            product = get_object_or_404(Product, id=edit_id, seller=request.user)
            product.name = request.POST.get('itemName')
            product.category = request.POST.get('category')
            product.price = request.POST.get('price')
            product.description = request.POST.get('description')
            product.condition = request.POST.get('condition')
            if request.FILES.get('itemImage'):
                product.image = request.FILES['itemImage']
            product.location = request.POST.get('location')
            product.contact = request.POST.get('contact')
            product.tags = request.POST.get('tags', '')
            product.save()
            messages.success(request, "Product updated successfully!")
            return redirect('sell')
        else:
            name = request.POST.get('itemName')
            category = request.POST.get('category')
            price = request.POST.get('price')
            description = request.POST.get('description')
            condition = request.POST.get('condition')
            image = request.FILES.get('itemImage')
            location = request.POST.get('location')
            contact = request.POST.get('contact')
            tags = request.POST.get('tags', '')
            if name and category and price and description and condition and image and location and contact:
                Product.objects.create(
                    name=name,
                    category=category,
                    price=price,
                    description=description,
                    condition=condition,
                    image=image,
                    location=location,
                    contact=contact,
                    tags=tags,
                    seller=request.user,
                    owner=request.user
                )
                messages.success(request, "Product added successfully!")
                return redirect('sell')
            else:
                messages.error(request, "All fields are required to add a product.")
    user_products = Product.objects.filter(seller=request.user).order_by('-posted_at')
    sell_paginator = Paginator(user_products, 8)
    sell_page_number = request.GET.get('page')
    sell_page_obj = sell_paginator.get_page(sell_page_number)
    return render(request, 'sell.html', {'user_products': sell_page_obj, 'edit_product': edit_product})

def buy(request):
    products = Product.objects.all().order_by('-posted_at')
    search_query = request.GET.get('q', '').strip()
    category = request.GET.get('category')
    price_max = request.GET.get('price_max')
    location = request.GET.get('location')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(tags__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    if category:
        products = products.filter(category__iexact=category)
    if price_max:
        products = products.filter(price__lte=price_max)
    if location:
        products = products.filter(location__icontains=location)
    for product in products:
        product.contact = re.sub(r'\D', '', str(product.contact))
    buy_paginator = Paginator(products, 8)
    buy_page_number = request.GET.get('page')
    buy_page_obj = buy_paginator.get_page(buy_page_number)
    return render(request, 'buy.html', {
        'products': buy_page_obj,
        'search_query': search_query,
    })

def submit_item(request):
    return render(request, 'submit_item.html')

@login_required
def swap(request):
    # Only show swap offers, no chat or form here
    search_query = request.GET.get('q', '').strip()
    swap_offers = SwapOffer.objects.exclude(user=request.user).order_by('-posted_at')
    if search_query:
        swap_offers = swap_offers.filter(
            Q(your_item__icontains=search_query) |
            Q(tags__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    swap_paginator = Paginator(swap_offers, 8)
    swap_page_number = request.GET.get('page')
    swap_page_obj = swap_paginator.get_page(swap_page_number)
    return render(request, 'swap.html', {
        'swap_offers': swap_page_obj,
        'search_query': search_query,
    })

@login_required
def swap_chat(request, swap_id):
    offer = get_object_or_404(SwapOffer, id=swap_id)
    if request.method == 'POST':
        content = request.POST.get('message')
        if content:
            SwapMessage.objects.create(
                offer=offer,
                sender=request.user,
                content=content
            )
    messages_qs = SwapMessage.objects.filter(offer=offer).order_by('sent_at')
    html = render_to_string('partials/swap_chat_messages.html', {
        'messages': messages_qs,
        'user': request.user,
    })
    return JsonResponse({'html': html})

@login_required
def donate(request):
    if request.method == "POST":
        Donation.objects.create(
            user=request.user,
            donationName=request.POST.get('donationName'),
            donationCategory=request.POST.get('donationCategory'),
            donationDate=request.POST.get('donationDate'),
            dropOffDate=request.POST.get('dropOffDate'),
            deliveryOption=request.POST.get('deliveryOption'),
            donationDescription=request.POST.get('donationDescription', ''),
            donationImage=request.FILES.get('donationImage')
        )
        messages.success(request, "Donation created successfully!")
        return redirect('donate')
    my_donations = Donation.objects.filter(user=request.user).order_by('-donationDate')
    return render(request, 'donate.html', {'my_donations': my_donations})

@login_required
def message_seller(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == "POST":
        content = request.POST.get("message")
        Message.objects.create(
            sender=request.user,
            recipient=product.owner,
            product=product,
            content=content
        )
        messages.success(request, "Message sent successfully!")
        return redirect('buy')
    return redirect('buy')

@login_required
def edit_product(request, product_id):
    product = get_object_or_404(Product, id=product_id, seller=request.user)
    if request.method == "POST":
        product.name = request.POST.get('itemName')
        product.category = request.POST.get('category')
        product.price = request.POST.get('price')
        product.description = request.POST.get('description')
        product.condition = request.POST.get('condition')
        if request.FILES.get('itemImage'):
            product.image = request.FILES['itemImage']
        product.location = request.POST.get('location')
        product.contact = request.POST.get('contact')
        product.tags = request.POST.get('tags', '')
        product.save()
        messages.success(request, "Product updated successfully!")
        return redirect('sell')
    return render(request, 'edit_product.html', {'product': product})

@login_required
def product_chat(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    Message.objects.filter(sent_at__lt=timezone.now() - timedelta(days=30)).delete()
    if request.method == "POST":
        content = request.POST.get("message")
        if content:
            Message.objects.create(
                sender=request.user,
                recipient=product.owner if product.owner != request.user else product.seller,
                product=product,
                content=content
            )
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        chat_messages = Message.objects.filter(product=product).order_by('sent_at')
        html = render_to_string('chat_window.html', {
            'product': product,
            'chat_messages': chat_messages,
            'user': request.user,
        })
        return JsonResponse({'html': html})
    return redirect('account')

@login_required
@require_POST
def delete_product(request, product_id):
    product = get_object_or_404(Product, id=product_id, seller=request.user)
    product.delete()
    messages.success(request, "Product deleted successfully!")
    return redirect('sell')

@login_required
@require_POST
def delete_swap(request, swap_id):
    offer = get_object_or_404(SwapOffer, id=swap_id, user=request.user)
    offer.delete()
    messages.success(request, "Swap offer deleted successfully!")
    return redirect('account')

@login_required
@require_POST
def delete_donation(request, donation_id):
    donation = get_object_or_404(Donation, id=donation_id, user=request.user)
    donation.delete()
    messages.success(request, "Donation deleted successfully!")
    return redirect('donate')