from django.urls import path, include  
from myApp import views

from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.jeevan, name='jeevan'),
    path('login.html', views.login, name='login'),
    path('jeevan.html', views.login, name='jeevan'),
    path('signup.html', views.signup, name='signup'),
    path('home.html', views.home, name='home'),
    path('buy.html', views.buy, name='buy'),
    path('sell.html', views.sell, name='sell'),
    path('donate.html', views.donate, name='donate'),
    path('swap.html', views.swap, name='swap'),
    path('account.html', views.account, name='account'),
    path('cart.html', views.cart, name='cart'),
    path('cart/sync/', views.sync_cart, name='sync_cart'),
    path('message_seller/<int:product_id>/', views.message_seller, name='message_seller'),
    path('login/submit/', views.login, name='login_submit'),
    path("cart/add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('edit-product/<int:product_id>/', views.edit_product, name='edit_product'),
    path('product_chat/<int:product_id>/', views.product_chat, name='product_chat'),
    path('logout/', auth_views.LogoutView.as_view(next_page='jeevan'), name='logout'),
    path('delete-product/<int:product_id>/', views.delete_product, name='delete_product'),
    path('delete-swap/<int:swap_id>/', views.delete_swap, name='delete_swap'),
    path('delete-donation/<int:donation_id>/', views.delete_donation, name='delete_donation'),
    path('swap/delete/<int:offer_id>/', views.delete_swap, name='delete_swap'),
    path('swap_chat/<int:swap_id>/', views.swap_chat, name='swap_chat'),
]

# Serve static and media files during development
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)