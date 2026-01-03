import json
import os
from django.urls import reverse
from django.test import TestCase, Client
from django.contrib.auth.models import User
from unittest.mock import patch, MagicMock

# Set up Gemini API key for tests
os.environ.setdefault('GEMINI_API_KEY', 'test_key_for_testing')

class LearnifyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='stud', password='x')
        self.client = Client()
        self.client.login(username='stud', password='x')

    def test_empty_message(self):
        url = reverse('learnify_chat')
        res = self.client.post(url, data=json.dumps({"message": ""}), content_type="application/json")
        self.assertEqual(res.status_code, 400)

    def test_requires_auth(self):
        c = Client()
        url = reverse('learnify_chat')
        res = c.post(url, data=json.dumps({"message": "Hi"}), content_type="application/json")
        self.assertEqual(res.status_code, 302)  # redirect to login

    def test_invalid_json(self):
        url = reverse('learnify_chat')
        res = self.client.post(url, data="invalid json", content_type="application/json")
        self.assertEqual(res.status_code, 400)

    def test_missing_message_key(self):
        url = reverse('learnify_chat')
        res = self.client.post(url, data=json.dumps({"wrong_key": "test"}), content_type="application/json")
        self.assertEqual(res.status_code, 400)

    @patch('assessment.views_learnify.requests.post')
    def test_successful_chat(self, mock_post):
        # Mock the Gemini API response
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{'text': 'Step 1: Do this\nStep 2: Do that'}]
                }
            }]
        }
        mock_post.return_value = mock_response

        url = reverse('learnify_chat')
        res = self.client.post(url, data=json.dumps({"message": "How to solve this?"}), content_type="application/json")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.content)
        self.assertIn('reply_html', data)
        self.assertIn('<ol>', data['reply_html'])
        self.assertIn('<li>Step 1: Do this</li>', data['reply_html'])

    @patch('assessment.views_learnify.requests.post')
    def test_throttling(self, mock_post):
        # Mock successful response
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{'text': 'Response'}]
                }
            }]
        }
        mock_post.return_value = mock_response

        url = reverse('learnify_chat')

        # First request should work
        res1 = self.client.post(url, data=json.dumps({"message": "Test"}), content_type="application/json")
        self.assertEqual(res1.status_code, 200)

        # Second request immediately should be throttled
        res2 = self.client.post(url, data=json.dumps({"message": "Test2"}), content_type="application/json")
        self.assertEqual(res2.status_code, 429)

    @patch('assessment.views_learnify.requests.post')
    def test_gemini_error_handling(self, mock_post):
        # Mock network error
        mock_post.side_effect = Exception("Connection timeout")

        url = reverse('learnify_chat')
        res = self.client.post(url, data=json.dumps({"message": "Test"}), content_type="application/json")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.content)
        self.assertIn('Network error calling Gemini', data['reply_html'])

    @patch('assessment.views_learnify.requests.post')
    def test_single_line_response(self, mock_post):
        # Mock single line response
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{'text': 'This is a single line response'}]
                }
            }]
        }
        mock_post.return_value = mock_response

        url = reverse('learnify_chat')
        res = self.client.post(url, data=json.dumps({"message": "Test"}), content_type="application/json")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.content)
        self.assertIn('<p>This is a single line response</p>', data['reply_html'])
