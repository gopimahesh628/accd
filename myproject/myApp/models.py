from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    first_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    mobile_number = models.CharField(max_length=15, blank=True, null=True)
    aadhaar_number = models.CharField(max_length=12, blank=True, null=True, unique=True)
    address = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
    else:
        instance.profile.save()

class Product(models.Model):
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=100, default='others')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tags = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True, null=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='products')
    condition = models.CharField(max_length=50, default='used')
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    location = models.CharField(max_length=255, default='Unknown')
    contact = models.CharField(max_length=20, default='N/A')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    posted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.product.name} (x{self.quantity}) in {self.cart.user.username}'s Cart"

    class Meta:
        unique_together = ('cart', 'product')

@receiver(post_save, sender=User)
def create_user_cart(sender, instance, created, **kwargs):
    if created:
        Cart.objects.create(user=instance)

class SwapOffer(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    your_item = models.CharField(max_length=100)
    desired_item = models.CharField(max_length=100)
    description = models.TextField()
    condition = models.CharField(max_length=20)
    image = models.ImageField(upload_to='swap_images/')
    location = models.CharField(max_length=100)
    contact = models.CharField(max_length=20)
    posted_at = models.DateTimeField(auto_now_add=True)
    tags = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.your_item} (wants {self.desired_item})"

class SwapMessage(models.Model):
    offer = models.ForeignKey(SwapOffer, related_name='swap_messages', on_delete=models.CASCADE)
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"SwapMsg by {self.sender.username} on {self.offer.your_item}"

class Donation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    donationName = models.CharField(max_length=100)
    donationCategory = models.CharField(max_length=50)
    donationDate = models.DateField()
    dropOffDate = models.DateField()
    deliveryOption = models.CharField(max_length=10, choices=[('drop', 'Drop Off'), ('pickup', 'Pickup')])
    donationDescription = models.TextField(blank=True)
    donationImage = models.ImageField(upload_to='donation_images/', blank=True, null=True)

    def __str__(self):
        return f"{self.donationName} ({self.donationCategory})"

class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, null=True, blank=True)
    content = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.product:
            return f"From {self.sender.username} to {self.recipient.username} about {self.product.name}"
        else:
            return f"From {self.sender.username} to {self.recipient.username}"