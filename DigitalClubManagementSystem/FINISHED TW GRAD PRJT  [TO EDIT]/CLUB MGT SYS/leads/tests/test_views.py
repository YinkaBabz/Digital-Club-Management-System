from django.test import TestCase
from django.shortcuts import reverse

# Create your tests here.

class LandingPageTest(TestCase):
    #todo some test
    def test_get(self):
        response=self.client.get(reverse("landing_page"))
        self.assertEqual(response.status_code,200)
        self.assertTemplateUsed(response,"landing.html")
    # def test_template_name(self):
    #     response=self.client.get(reverse("landing_page"))
    #     self.assertTemplateUsed(response,"landing.html")