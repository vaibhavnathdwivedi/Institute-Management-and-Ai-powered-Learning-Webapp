# Learnify Assistant - AI-Powered Learning Assistant

## Overview
Learnify is an AI-powered learning assistant integrated into the school management system. It provides students with instant help during assessments by allowing them to ask questions about problems they're struggling with.

## Features
- **Floating Chat Widget**: A chat interface that appears as a floating action button
- **AI-Powered Responses**: Uses Google's Gemini AI to provide step-by-step explanations
- **Question Integration**: Students can copy assessment questions directly to the chat
- **Role-Based Access**: Only students can ask questions (teachers can view but not use)
- **Rate Limiting**: Prevents abuse with throttling (1 request per 3 seconds)
- **Responsive Design**: Works on desktop and mobile devices

## Setup Instructions

### 1. Environment Configuration
Add the following environment variable to your `.env` file:
```bash
GEMINI_API_KEY=your_gemini_api_key_here
```

### 2. Get Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/)
2. Sign in with your Google account
3. Create a new API key
4. Copy the key and add it to your environment variables

### 3. Database Setup
Run migrations to ensure the cache system works properly:
```bash
python manage.py migrate
```

### 4. Static Files
Collect static files in production:
```bash
python manage.py collectstatic
```

## How It Works

### For Students:
1. **During Assessment**: A floating 💡 button appears in the bottom-right corner
2. **Click to Chat**: Click the button to open the Learnify chat interface
3. **Ask Questions**: Type your question or use "Ask Learnify" button next to questions
4. **Get Help**: Receive step-by-step explanations from the AI assistant

### For Teachers/Administrators:
- Can see the Learnify widget but cannot ask questions
- Can monitor student usage through the interface
- Full access to view questions and responses

## API Endpoints

### POST `/assessment/learnify/chat/`
Accepts JSON payload:
```json
{
  "message": "How do I solve this math problem?"
}
```

Returns:
```json
{
  "reply_html": "<ol><li>Step 1: ...</li><li>Step 2: ...</li></ol>"
}
```

## File Structure
```
assessment/
├── views_learnify.py          # Main Learnify view logic
└── tests.py                   # Test cases for Learnify

static/learnify/
├── learnify.css               # Styling for chat interface
└── learnify.js                # JavaScript functionality

templates/assessment/
└── take_assessment.html       # Updated with Learnify integration
```

## Testing
Run the test suite to ensure Learnify is working:
```bash
python manage.py test assessment.tests.LearnifyTests
```

## Security Features
- **CSRF Protection**: All requests are protected with CSRF tokens
- **Authentication Required**: Only logged-in users can access Learnify
- **Rate Limiting**: Prevents spam and abuse
- **Input Sanitization**: All input is escaped to prevent XSS
- **Error Handling**: Graceful error handling for API failures

## Customization Options

### System Prompt
Modify the `SYSTEM_PROMPT` in `views_learnify.py` to customize the AI's behavior:
```python
SYSTEM_PROMPT = "You are a helpful math tutor. Always provide detailed explanations."
```

### Styling
Customize the appearance by editing `static/learnify/learnify.css`.

### Rate Limiting
Adjust the throttling window in `views_learnify.py`:
```python
def _throttle(user_id: int, window_seconds: int = 5) -> bool:
```

## Troubleshooting

### "Error: Gemini API key is not configured"
- Check that `GEMINI_API_KEY` is set in your environment variables
- Verify the API key is valid and has sufficient quota

### "You are sending messages too fast"
- Wait a few seconds between messages
- This is normal behavior to prevent abuse

### Chat widget not appearing
- Ensure Learnify CSS and JS are loaded in the template
- Check browser console for JavaScript errors
- Verify the user has student role

## Performance Considerations
- API calls are cached to prevent duplicate requests
- Responses are formatted as HTML for better presentation
- Rate limiting prevents server overload
- Chat history is not stored (stateless design)

## Future Enhancements
- Chat history persistence
- Subject-specific AI models
- Integration with assessment analytics
- Multi-language support
- Voice input/output
