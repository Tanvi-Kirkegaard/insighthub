# InsightHub

## Django Advanced Project

InsightHub is a topic-centred, collaborative survey platform built with Django and Django REST Framework.

The idea behind InsightHub is simple: surveys become more useful when they are organised around subjects that people can explore and build on.

Instead of treating every survey as an isolated questionnaire, InsightHub groups surveys into reusable **Topics**, such as education, technology, wellbeing and research.

Users can discover existing surveys, create questionnaires, collaborate on survey development and participate in surveys around shared interests.

The longer-term vision is to develop InsightHub into a community-oriented platform for collecting and exploring insights.

## 1. Project Overview

InsightHub separates Topics from Surveys because they serve different purposes.

- **Topic:** A broader subject or area of interest.
- **Survey:** A specific questionnaire associated with a Topic.
- **Question:** An individual item within a Survey.
- **Choice:** A reusable answer option.
- **SurveySubmission:** A recorded survey submission.
- **Answer:** A response to an individual Question.

For example, the Topic "Technology and Innovation" might contain surveys about artificial intelligence, digital tools and workplace technology.

This structure allows related surveys to be discovered together rather than existing as disconnected questionnaires.

## 2. Main Features

### Topic Management

Users can:

- Browse Topics.
- View Topic details.
- Create new Topics.
- Edit existing Topics.
- Delete Topics when permitted.
- Discover Surveys associated with each Topic.

Topic validation helps prevent invalid or duplicate titles.

Topics referenced by Surveys are protected against deletion.

### Survey Management

InsightHub supports:

- Survey creation and editing.
- Survey ownership.
- Survey collaborators.
- Launch and expiration dates.
- Survey search and filtering.
- Sorting by creation, launch or expiration date.
- Survey status indicators.
- Survey detail pages.

Survey scheduling is validated to prevent invalid date combinations.

### Survey Lifecycle Protection

InsightHub includes server-side restrictions designed to protect questionnaire integrity.

Before a Survey launches, authorised users can create, edit and delete Questions.

Once a Survey launches:

- Questions cannot be added.
- Existing Questions cannot be edited.
- Questions cannot be deleted.
- Survey content fields become read-only.
- The expiration date remains editable by authorised users.

These restrictions also apply to direct HTTP requests.

The purpose is to preserve questionnaire consistency once participation begins.

### Question Management

InsightHub supports three Question types:

1. Text
2. Single choice
3. Multiple choice

Questions also support:

- Required or optional answers.
- Configurable display order.
- Reusable answer Choices.
- Form validation.

Text questions cannot contain answer Choices.

Single-choice and multiple-choice questions require at least two answer Choices.

### Reusable Answer Choices

Answer Choices can be reused across multiple Questions and Surveys.

Examples include:

- Very satisfied
- Satisfied
- Neutral
- Dissatisfied
- Very dissatisfied

Users can create additional Choices through the questionnaire-building interface.

Django Admin also supports Choice management.

### Survey Participation

InsightHub provides a participant-facing questionnaire interface.

Participants can:

- Open available Surveys.
- Answer text questions.
- Select single or multiple answers.
- Submit completed questionnaires.
- Receive submission confirmation.

The application validates responses before saving them.

Survey submissions and their associated Answers are stored in PostgreSQL.

Database transactions help preserve consistency during submission.

## 3. Authentication and Permissions

InsightHub uses a custom Django User model extending AbstractUser.

Authentication functionality includes:

- User registration.
- Login.
- Logout.
- Password hashing.
- Authentication-aware navigation.

### User Groups

Two groups are defined:

**Survey Managers**

Users with management permissions for relevant survey operations.

**Survey Contributors**

Users who can contribute to survey creation and management according to their permissions.

Newly registered users are automatically assigned to the Survey Contributors group.

### Object-Level Permissions

InsightHub combines Django permissions with object-level access checks.

For example:

- Survey owners can manage their Surveys.
- Survey Managers have additional management permissions.
- Survey collaborators can manage Questions before launch.
- Unauthorised users cannot modify protected objects.
- Superusers have administrative access.

Sensitive operations are protected server-side rather than relying only on hidden interface elements.

## 4. REST API

InsightHub includes a REST API implemented using Django REST Framework.

The API is available under the versioned URL prefix:

`/api/v1/`

The implemented API provides a machine-readable interface to selected application resources.

Django REST Framework is used for:

- Serialisation.
- API views.
- HTTP responses.
- Access control.
- Automated API testing.

The API complements the server-rendered Django interface rather than replacing it.

The API implementation is intentionally limited in scope and can be extended with additional endpoints in future versions.

## 5. Asynchronous CSV Exports

InsightHub includes a locally developed asynchronous CSV export implementation using:

- Celery
- Redis
- PostgreSQL
- Django FileField storage

### Export Processing

The export workflow is designed to:

1. Create an ExportJob.
2. Queue a Celery task.
3. Process the task in a background worker.
4. Retrieve Survey submissions and Answers.
5. Generate a CSV file.
6. Update the ExportJob status.
7. Record processing errors when necessary.

ExportJob supports four statuses:

- Pending
- Processing
- Completed
- Failed

CSV generation includes protection against spreadsheet formula injection.

### Local Verification

Genuine asynchronous execution has been successfully verified locally.

The verification included:

- Running Redis in Docker.
- Starting a separate Celery worker.
- Queueing a task using `.delay()`.
- Processing the task asynchronously.
- Generating a CSV containing actual Survey response data.
- Confirming the completed ExportJob status.

### Production Limitation

Asynchronous CSV exports are not currently available in the deployed Render application.

The Render Free plan does not provide the required background worker under the current configuration.

Persistent private storage for generated CSV files also requires additional production configuration.

The asynchronous implementation is therefore considered **locally verified but not production-ready**.

The production deployment prioritises the stable Survey application.

## 6. Application Architecture

InsightHub uses separate Django applications with distinct responsibilities.

### Deployed Applications

| Application | Responsibility |
|---|---|
| core | Homepage and shared functionality |
| catalogue | Topic management |
| surveys | Survey, Question and Choice management |
| accounts | Authentication, users and permissions |
| responses | Survey participation and answer storage |
| api | REST API |

### Additional Local Application

| Application | Responsibility |
|---|---|
| exports | Asynchronous CSV generation and ExportJob tracking |

The exports application remains under local development and is not part of the current production deployment.

### Main Database Relationships

- Topic → Survey: One-to-many
- Survey → Question: One-to-many
- Survey → SurveySubmission: One-to-many
- SurveySubmission → Answer: One-to-many
- Question ↔ Choice: Many-to-many
- Survey ↔ User collaborators: Many-to-many
- Answer ↔ selected Choices: Many-to-many

These relationships support reusable questionnaire components, collaboration and structured response storage.

## 7. Technology Stack

InsightHub uses:

- Python 3.13.3
- Django 6.1.1
- Django REST Framework
- PostgreSQL
- Django Template Language
- HTML
- CSS
- WhiteNoise
- Git
- GitHub
- Render

The local asynchronous implementation additionally uses:

- Celery 5.7.0
- Redis
- Docker Desktop

PostgreSQL is used for both local development and production.

## 8. Installation and Local Setup

### Prerequisites

Install:

- Python 3.13.3
- PostgreSQL
- Git
- pip
- Python venv

Docker and Redis are optional for running the locally developed asynchronous export functionality.

### Clone the Repository

```bash
git clone -b advanced https://github.com/Tanvi-Kirkegaard/insighthub.git
```

Navigate to the Django project directory:

```bash
cd insighthub/insighthub
```

This directory contains `manage.py`.

### Create a Virtual Environment

On Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

The dependency file contains the packages required by the project.

### Configure PostgreSQL

Create an empty PostgreSQL database for local development.

Configure the database connection using environment variables.

Create a `.env` file in the Django project directory, alongside `manage.py`.

Example:

```dotenv
DB_NAME=insighthub_advanced
DB_USER=postgres
DB_PASSWORD=replace_with_your_local_password
DB_HOST=localhost
DB_PORT=5432

SECRET_KEY=replace_with_a_secure_django_secret_key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

Replace the example values with your own configuration.

The application reads database credentials from environment variables.

Do not commit `.env` to GitHub.

The `.env` file is excluded through `.gitignore`.

### Apply Database Migrations

```bash
python manage.py migrate
```

This creates the database tables required by the installed applications.

The application uses Django migrations rather than requiring a pre-populated database.

### Create an Administrator

```bash
python manage.py createsuperuser
```

Follow Django's prompts to create an administrator account.

### Start the Development Server

```bash
python manage.py runserver
```

Open:

http://127.0.0.1:8000/

Django Admin is available at:

http://127.0.0.1:8000/admin/

The administrator can create initial Topics and Surveys.

## 9. Running Automated Tests

Run the complete test suite:

```bash
python manage.py test
```

Run Django's system checks:

```bash
python manage.py check
```

The two commands serve different purposes.

`check` verifies Django configuration and registered application checks.

`test` executes automated tests covering application behaviour.

### Verified Test Baseline

The deployed application changes passed **108 automated tests** before the final GitHub deployment.

Additional export-specific tests were subsequently developed and passed locally.

These include:

- Anonymous export request protection.
- Unauthorised export request protection.
- Authorised export queueing.
- Requester-only export status access.

The asynchronous export tests have not been included in the deployed application baseline.

## 10. Running Celery Locally

This section applies to the local asynchronous development implementation.

### Start Redis

Redis runs in a Docker container named:

`insighthub-redis`

Confirm that the container is running:

```powershell
docker ps
```

### Start the Celery Worker

In the project virtual environment:

```powershell
python -m celery -A insighthub worker --loglevel=info --pool=solo
```

The worker should display `ready` when successfully started.

The `solo` pool is used for local Windows development.

### Queue an Export

The local export implementation uses:

```python
generate_survey_csv.delay(export_job_id)
```

This sends the task to the Redis broker for background processing.

The Celery worker processes the task and updates the corresponding ExportJob.

The export implementation requires the local exports application and its migrations to be installed.

It should not be enabled in production without a configured broker, worker and appropriate private file storage.

## 11. Deployment

InsightHub is deployed using Render.

### Production Infrastructure

- Render Web Service
- Render PostgreSQL database
- Frankfurt region
- Free service plans

The production application uses PostgreSQL for persistent relational data.

WhiteNoise handles static assets.

The application is served using Gunicorn.

### Start Command

```bash
gunicorn insighthub.wsgi:application
```

### Environment Configuration

Production credentials are configured through Render environment variables.

Sensitive information must not be hardcoded or committed to GitHub.

### Database Migrations

Django migrations must be applied to the production PostgreSQL database when required.

The production administrator account is created separately from the local development database.

### Production Verification

The following functionality has been verified on Render:

- Homepage loading.
- CSS and static assets.
- Topic catalogue.
- Survey catalogue.
- Production Django Admin login.
- Survey creation.
- Question creation.
- Text, single-choice and multiple-choice questionnaire authoring.

The deployed database includes demonstration Topics and Surveys.

### Deployment Limitations

The Render Free PostgreSQL database is scheduled to expire on **6 January 2027**.

Production email delivery is not configured.

Asynchronous CSV exports are not currently deployed.

## 12. Security and Data Protection

InsightHub uses several Django security mechanisms:

- Django authentication.
- Password hashing.
- CSRF protection.
- Server-side form validation.
- Django ORM queries.
- Permission checks.
- Survey ownership checks.
- Object-level access restrictions.
- Environment variables for credentials.
- Template escaping.
- Controlled questionnaire editing after launch.

The local CSV export implementation also includes protection against spreadsheet formula injection.

Generated CSV files may contain respondent data and must not be committed to the repository.

The production export workflow requires private persistent storage and authorised download handling before deployment.

## 13. User Interface and Design

InsightHub uses Django templates and a shared base layout.

The interface includes:

- Responsive navigation.
- Topic and Survey catalogues.
- Search and filtering.
- Sorting controls.
- Survey status indicators.
- Empty-state messages.
- Reusable interface components.
- Form validation messages.
- Confirmation pages.

Named and namespaced Django URLs are used to support maintainable navigation.

The interface is designed to remain lightweight and understandable.

## 14. Typical User Workflow

A typical workflow is:

1. Browse available Topics.
2. Select an existing Topic or create a new one.
3. Create a Survey.
4. Define its launch and expiration dates.
5. Add Questions before the Survey launches.
6. Create reusable answer Choices when required.
7. Allow participants to submit responses while the Survey is open.
8. Preserve questionnaire structure after launch.
9. Extend the expiration date when authorised.

This workflow combines reusable content organisation with structured participation.

## 15. Project Status

InsightHub is a functional Django Advanced survey application deployed on Render.

### Implemented and Verified

- Topic management.
- Survey management.
- Question management.
- Reusable Choices.
- Custom User model.
- Registration, login and logout.
- User groups and permissions.
- Survey ownership and collaborators.
- Survey participation.
- Response storage.
- REST API.
- PostgreSQL integration.
- Automated tests.
- Cloud deployment.

### Locally Verified

- Celery and Redis integration.
- Asynchronous CSV generation.
- ExportJob status tracking.
- Export request permission checks.
- Export queueing.

### Not Yet Production-Ready

- Cloud background worker.
- Persistent private export storage.
- Completed user-facing export download workflow.
- Production email delivery.

These limitations are documented rather than presented as completed functionality.

## 16. Future Development

Potential enhancements include:

- Reusable groups of answer Choices.
- Survey duplication.
- More detailed survey results and analytics.
- Secure downloadable exports.
- Cloud-based asynchronous processing.
- Email notifications.
- Improved administrative reporting.
- More advanced collaboration tools.
- Additional REST API endpoints.
- Enhanced user profiles.

These features would build on the existing application architecture.

## 17. Design Principles

InsightHub follows several principles:

**Separation of concerns**

Each Django application has a distinct responsibility.

**Reusable components**

Topics, Choices, templates, forms and permission logic are designed for reuse.

**Data integrity**

Validation and server-side restrictions protect questionnaire consistency.

**Security**

Authentication and permissions are enforced in application logic.

**Maintainability**

Named URLs, class-based views, Django forms and modular applications reduce unnecessary coupling.

**Incremental development**

Features are implemented and tested in manageable stages.

## 18. Project Purpose

InsightHub was developed as an individual SoftUni Django Advanced project.

Its purpose is to demonstrate the design and implementation of a cohesive Django application using:

- Relational database modelling.
- Authentication and permissions.
- Object-oriented programming.
- Class-based views.
- Form validation.
- REST API development.
- Automated testing.
- Asynchronous task processing.
- Cloud deployment.

The project focuses on meaningful relationships between data rather than treating models as isolated technical requirements.

InsightHub is both a functional survey application and a foundation for a more complete collaborative survey platform.

## 19. Repository

GitHub repository:

https://github.com/Tanvi-Kirkegaard/insighthub

Django Advanced branch:

https://github.com/Tanvi-Kirkegaard/insighthub/tree/advanced

The `main` branch preserves the earlier Django Basics implementation.

The `advanced` branch contains the Django Advanced development work.