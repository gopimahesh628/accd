pytest.ini:
[pytest]
DJANGO_SETTINGS_MODULE = myproject.settings
python_files = tests.py test_*.py *_tests.py

myApp/test_hello_pytest.py:
import pytest
from django.urls import reverse

@pytest.mark.django_db
def test_hello_view(client):
    response = client.get(reverse('hello'))
    assert response.status_code == 200
    assert b'Hello, World!' in response.content