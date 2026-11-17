# EFFECOM Backend — Current Codebase Understanding

This is the working summary of the backend codebase after a first pass through the key Django entry points and app modules. It is meant to give context before continuing with implementation or fixes.

## 1. Project shape

The repository root is `effecom-backend`, and the actual Django project sits under `effecom-backend/effecom`.

The app entry point is:

- `effecom/manage.py` — standard Django management bootstrap.

The project configuration is centered in:

- `effecom/effecom/settings.py` — environment-based configuration, installed apps, middleware, database configuration, JWT, cookie policy, guest limits, Sunbird integration settings, and caption/transcription limits.
- `effecom/effecom/urls.py` — top-level routing for all API endpoints.

## 2. Core technology stack

This backend is a Django REST Framework service with these main concerns:

- Authentication and user accounts
- Guest-access translation flow with quotas and signed guest sessions
- External AI provider integration with Sunbird
- Text-to-speech (TTS)
- Speech-to-text (STT)
- Authenticated video captioning and export

The codebase uses:

- Django + DRF
- custom `account.User` instead of the default auth user model
- JWT tokens stored in secure HttpOnly cookies
- guest session cookies and signed tokens for anonymous usage
- backend service calls to Sunbird for translation, language detection, and speech processing
- local caption generation with PyAV + Faster-Whisper for uploaded videos

## 3. Top-level app structure

Main app folders under `effecom-backend/effecom/`:

- `account/` — user registration/login/logout, JWT cookie management, activity history, custom user model
- `translation/` — language catalog, guest sessions, translation request records, quota management, provider integration
- `tts/` — text-to-speech API endpoint
- `stt/` — speech-to-text API endpoint
- `captions/` — video upload + processing + caption jobs + export
- `settings/` — app present in `INSTALLED_APPS`; likely settings/config related functionality
- `profiles/` — user profile related code (not fully inspected yet)

## 4. High-level routing

From `effecom/effecom/urls.py`:

- `/admin/` — Django admin
- `/api/v1/auth/` — account auth endpoints
- `/api/v1/` — translation versioned APIs (`translation/urls_v1.py`)
- `/api/v1/account/history/` — user activity history
- `/api/v1/translate/` — translation endpoints
- `/api/v1/tts/` — TTS endpoint
- `/api/v1/stt/` — STT endpoint
- `/api/v1/` — captions URLs

## 5. Authentication and account flow

The `account` app defines:

- `User(AbstractUser)` with `email = models.EmailField(unique=True)`
- `Activity` model tracking per-user actions for TTS, STT, and translation

Authentication logic in `account/views.py` includes:

- `RegisterView` — register a user, create auth cookies, return account info
- `LoginView` — validate credentials and issue JWT cookies
- `RefreshView` — refresh the short-lived access token from the refresh cookie
- `LogoutView` — blacklist refresh token and clear cookies
- `CurrentAccountView` — fetch/update current user account
- `ActivityListView` — list recent activity for the authenticated user

A key security pattern is that JWTs are not stored in localStorage; they are issued as HttpOnly cookies using settings like:

- `JWT_ACCESS_COOKIE_NAME = "effecom_access"`
- `JWT_REFRESH_COOKIE_NAME = "effecom_refresh"`
- `JWT_COOKIE_SAMESITE`
- `JWT_COOKIE_SECURE`

This is a strong cookie-based auth setup intended for browser-first usage.

## 6. Translation domain

The `translation` app is one of the most important modules.

### Models

- `Language` — canonical language list with booleans for translation/STT/TTS support and active status
- `GuestSession` — anonymous session tracking with IP/user-agent hashing, usage counters, expiry
- `TranslationRequest` — stores each translation request with source/target language, text, result, provider payload, status, and owner (user or guest session)

### Behavior

`translation/services.py` contains the actual translation orchestration:

- `detect_language(text)` -> calls Sunbird `/tasks/language_id`
- `translate(owner, validated_data)` -> reserves quota, calls Sunbird translation endpoint, stores result, logs Activity for authenticated users

Important behavior:

- Authenticated users have daily quotas and per-request character limits
- Guest users are tied to a signed guest session with session expiry and usage tracking
- Quota enforcement is done before calling the external provider
- Failed provider calls mark translation rows as failed and roll back guest usage counters

### API endpoints

From `translation/urls_v1.py`:

- `GET /api/v1/languages/` — list active languages; optionally filter by capability
- `POST /api/v1/language-detection/` — detect language for text input
- `POST /api/v1/guest/session/` — create or refresh anonymous guest session cookie
- `GET /api/v1/guest/usage/` — get guest translation usage summary
- `POST /api/v1/translations/` — create a translation request
- `GET /api/v1/translations/` — list authenticated user translations
- `GET /api/v1/translations/<id>/` — fetch one translation owned by the caller

The design clearly separates authenticated users from anonymous guest sessions while preserving history and quota logic.

## 7. TTS and STT APIs

### TTS

`tts/views.py`:

- Accepts JSON payload
- Validates request via serializer
- Adds `response_mode: "url"`
- Calls Sunbird `/tasks/audio/speech`
- Returns the provider result directly to the frontend
- Stores activity when the user is authenticated

### STT

`stt/views.py`:

- Uses multipart upload parsing
- Supports either authenticated user or guest session ownership
- Validates request payload
- Delegates to `stt/services.py` for transcribe flow

## 8. Captions feature and video workflow

The `captions` app is a larger feature set. From `captions/models.py`:

- `Video` — uploaded media record with status, progress, heartbeat, file metadata, detected language, error message
- `CaptionTrack` — per-video, per-language caption segment set with JSON segments
- `CaptionUploadTicket` — short-lived upload token for secure direct uploads

The view layer (`captions/views.py`) supports:

- list videos for the authenticated user
- create a video record from upload
- generate an upload ticket for direct upload flow
- retrieve, delete, and process a video
- fetch caption tracks and download SRT/VTT-style exports
- serve media files back to the client

This is a substantial workflow feature: the system stores the video, extracts audio from it, transcribes locally, and exports caption tracks. The implementation is built for user-owned processing and supports retry/resume semantics via progress and heartbeat tracking.

## 9. Configuration and env-driven behavior

`settings.py` loads environment variables from `.env` and uses defaults for local development. It configures many provider/restriction settings including:

- Sunbird base URL and auth settings
- timeouts for translation/STT/TTS tasks
- file size and duration limits
- guest quotas and authenticated quotas
- cookie security options
- allowed hosts and CORS-friendly values

This project is clearly designed to be environment-driven rather than hardcoded.

## 10. Security and operational patterns

Observed patterns relevant to continuing work:

- CSRF protection for registration/login/refresh endpoints
- JWTS in HttpOnly secure cookies
- guest token signing via Django `TimestampSigner`
- IP and user-agent hashing for guest sessions
- validation before external calls
- provider failures converted into controlled backend errors
- per-user activity logging for audit/history

## 11. Main technical assumptions to keep in mind

The backend is not a generic CRUD app. It is a service backend for multilingual media tools, meaning the important concerns are:

- quota protection and request validation
- external AI request reliability
- secure user/guest separation
- storing provider payloads and statuses for downstream debugging
- supporting media processing jobs with progress tracking

## 12. Likely next work areas

Based on current structure, the most likely future work will be in one of these modules:

- `translation/` — quota, guest session logic, provider fallbacks, translation API behavior
- `captions/` — processing state machine, queueing, file storage, export behavior
- `account/` — account lifecycle, auth cookies, history
- `stt/` and `tts/` — request validation and provider compatibility

This project is structured around domain apps rather than a single monolithic API file, which makes it suitable for targeted module work.

## 13. Summary

The codebase is a Django backend for multilingual AI-assisted tools, with a strong emphasis on:

- guest and signed-in user separation
- external Sunbird integration for translation, TTS, and language detection
- local captioning with video processing pipeline
- secure cookie-based auth and quota enforcement

That gives us a solid baseline before moving forward with any requested feature work or debugging.
