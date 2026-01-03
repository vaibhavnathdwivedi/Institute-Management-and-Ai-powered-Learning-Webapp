# THT - School Management System

A comprehensive Django-based school management system with AI-powered learning assistance.

## Overview

THT is a modern school management platform that integrates multiple educational tools and features, including an AI-powered learning assistant called Learnify that provides students with instant help during assessments.

## Key Features

### 🎓 Core School Management
- **User Management**: Role-based access for students, teachers, and administrators
- **Assessment System**: Create, manage, and take assessments with various question types
- **Competition Hub**: Organize and manage academic competitions
- **Forum System**: Discussion boards for collaborative learning
- **Practice Hub**: Additional practice materials and exercises
- **School Management**: Administrative tools for school operations
- **Notifications**: Real-time notification system

### 🤖 Learnify AI Assistant
- **AI-Powered Help**: Uses Google's Gemini AI to provide step-by-step explanations
- **Floating Chat Widget**: Accessible chat interface during assessments
- **Question Integration**: Students can copy assessment questions directly to chat
- **Rate Limiting**: Prevents abuse with throttling mechanisms
- **Responsive Design**: Works seamlessly on desktop and mobile devices

## Technology Stack

- **Backend**: Django 5.0+ with Django REST Framework
- **Database**: PostgreSQL
- **AI Integration**: Google Generative AI (Gemini)
- **Frontend**: HTML5, CSS3, JavaScript with Bootstrap
- **Static Files**: Whitenoise for static file serving
- **Environment Management**: python-dotenv

## Installation & Setup

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- Node.js (for frontend assets, if applicable)

### 1. Clone the Repository
```bash
git clone <repository-url>
cd THT
```

### 2. Create Virtual Environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Unix/MacOS
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Configuration
Create a `.env` file in the project root with the following variables:
```env
SECRET_KEY=your_django_secret_key_here
ALLOWED_HOSTS=localhost,127.0.0.1
GEMINI_API_KEY=your_gemini_api_key_here
DATABASE_URL=postgresql://username:password@localhost:5432/your_database_name
```

### 5. Database Setup
```bash
# Create database in PostgreSQL
createdb your_database_name

# Run migrations
python manage.py migrate
```

### 6. Create Superuser
```bash
python manage.py createsuperuser
```

### 7. Collect Static Files
```bash
python manage.py collectstatic
```

### 8. Run Development Server
```bash
python manage.py runserver
```

## Project Structure

```
THT/
├── manage.py                    # Django management script
├── requirements.txt             # Python dependencies
├── .env                         # Environment variables (create this)
├── README.md                    # This file
├── LEARNIFY_README.md          # Detailed Learnify documentation
├── UI_CHANGELOG.md             # UI changes log
├── school_mgmt/                # Django project settings
│   ├── settings.py            # Main settings file
│   ├── urls.py                # Root URL configuration
│   └── wsgi.py                # WSGI configuration
├── accounts/                   # User management app
├── assessment/                 # Assessment system app
│   ├── views_learnify.py      # Learnify AI assistant logic
│   └── tests.py               # Assessment tests
├── competitionhub/            # Competition management app
├── forum/                     # Forum/discussion app
├── practicehub/               # Practice materials app
├── notifications/             # Notification system app
├── schools/                   # School management app
├── static/                    # Static files (CSS, JS, images)
│   └── learnify/             # Learnify-specific assets
├── templates/                 # HTML templates
└── media/                     # User uploaded files
```

## API Endpoints

### Authentication
- `POST /accounts/login/` - User login
- `POST /accounts/logout/` - User logout
- `POST /accounts/register/` - User registration

### Assessment
- `GET /assessment/` - List assessments
- `POST /assessment/create/` - Create new assessment
- `POST /assessment/take/<id>/` - Take assessment
- `POST /assessment/learnify/chat/` - Learnify AI chat

### Competition Hub
- `GET /competitionhub/` - List competitions
- `POST /competitionhub/create/` - Create competition

### Forum
- `GET /forum/` - Forum categories
- `POST /forum/post/` - Create forum post

## Learnify AI Assistant

Learnify provides instant AI-powered help to students during assessments. For detailed setup and usage instructions, see [LEARNIFY_README.md](LEARNIFY_README.md).

### Key Features:
- Step-by-step problem explanations
- Rate limiting (1 request per 3 seconds)
- Role-based access (students only)
- Responsive chat interface
- CSRF protection and input sanitization

## Testing

Run the test suite:
```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test assessment.tests
python manage.py test accounts.tests

# Run Learnify-specific tests
python manage.py test assessment.tests.LearnifyTests
```

## Security Features

- **CSRF Protection**: All forms protected with CSRF tokens
- **Authentication Required**: Secure role-based access control
- **Rate Limiting**: Prevents API abuse and spam
- **Input Sanitization**: XSS prevention through proper escaping
- **Environment Variables**: Sensitive data stored securely
- **PostgreSQL**: Secure database with proper connection handling

## Performance Considerations

- **Static File Serving**: Optimized with Whitenoise
- **Database Queries**: Optimized with select_related and prefetch_related
- **Caching**: API responses cached to prevent duplicate requests
- **Rate Limiting**: Prevents server overload
- **Efficient Asset Management**: Minified CSS and JS in production

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Troubleshooting

### Common Issues

**Database Connection Error**
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env file
- Verify database credentials

**Gemini API Not Working**
- Check GEMINI_API_KEY in environment variables
- Verify API key has sufficient quota
- Check network connectivity

**Static Files Not Loading**
- Run `python manage.py collectstatic`
- Check DEBUG setting in production
- Verify static file permissions

**Learnify Widget Not Appearing**
- Ensure user has student role
- Check browser console for JavaScript errors
- Verify Learnify CSS and JS are loaded

## Deployment

### Production Setup
1. Set `DEBUG = False` in settings
2. Configure proper `ALLOWED_HOSTS`
3. Set up production database
4. Configure static file serving
5. Set up web server (Nginx + Gunicorn)
6. Configure environment variables
7. Run `python manage.py collectstatic --noinput`

### Environment Variables Required for Production
- `SECRET_KEY` (unique, strong secret)
- `ALLOWED_HOSTS` (comma-separated domains)
- `DATABASE_URL` (PostgreSQL connection string)
- `GEMINI_API_KEY` (Google AI API key)

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Check the [LEARNIFY_README.md](LEARNIFY_README.md) for Learnify-specific issues
- Review the troubleshooting section above
- Open an issue on the repository for bug reports
- Contact the development team for technical support

## Future Enhancements

- **Multi-language Support**: Internationalization for global use
- **Advanced Analytics**: Detailed learning analytics dashboard
- **Mobile App**: Native mobile applications
- **Video Conferencing**: Integrated virtual classroom features
- **Advanced AI Features**: Subject-specific AI models and voice interaction
- **API Documentation**: Comprehensive API documentation with Swagger
- **Microservices Architecture**: Scalable microservices deployment