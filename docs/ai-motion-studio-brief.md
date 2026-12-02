# AI MOTION STUDIO — MVP DEVELOPMENT

Act as a senior full-stack developer, UI/UX designer, and software architect.

Build a simple, premium, private AI video generation web application called **AI Motion Studio**, using the attached image as the primary UI design reference.

This is an initial MVP and simulation. Prioritize simplicity, usability, security, maintainability, and minimal operating costs. The application will eventually connect to the Kling AI API.

Do not overengineer the application.

## 1. PROJECT OBJECTIVES

Create a private web application where authorized users can:

- Log in securely.
- Upload an image.
- Write a generation prompt.
- Save and reuse prompts.
- Select an AI model.
- Select video duration and aspect ratio.
- Generate videos using the configured API.
- Monitor generation status.
- Preview and download generated videos.
- Access previous generation history.

The administrator must be able to configure the API credentials directly from a simple admin dashboard without editing source code.

For now, build the application with a fully functional Simulation Mode so that all workflows can be tested before connecting a real API.

## 2. UI DESIGN DIRECTION

Use the attached image as the primary visual reference.

Follow its visual characteristics, but adapt the layout to an AI video generation application instead of copying its portfolio content.

Design direction:

- Premium dark-mode interface.
- Near-black main background.
- Dark charcoal content panels.
- Large rounded corners.
- Subtle emerald and teal gradient glows.
- Thin, subtle borders.
- Clean and minimal typography.
- Soft shadows and layered surfaces.
- Generous spacing.
- Minimal outline icons.
- Smooth micro-interactions.
- Modern, elegant, and professional appearance.

Suggested design system:

- Background: #0C0B10
- Surface: #1C1C22
- Secondary surface: #24242B
- Primary accent: #2DD4BF
- Primary text: #F5F5F5
- Secondary text: #92929E
- Border radius: 16–28px
- Font: Plus Jakarta Sans
- Icons: Lucide Icons

Avoid excessive gradients, unnecessary decorative elements, excessive glassmorphism, and cluttered layouts.

The application should feel like a premium creative production tool, not a generic admin dashboard.

## 3. APPLICATION LAYOUT

Create a desktop-first responsive interface with three primary areas.

### Left Sidebar

Use a compact icon-based navigation sidebar inspired by the reference image.

Navigation:

- Studio
- Generation History
- Saved Prompts
- Settings
- Admin Panel — visible only to administrators
- Logout

Include tooltips for navigation icons and an expandable sidebar if appropriate.

### Main Workspace

The main workspace contains all video generation controls.

Arrange the controls logically:

1. Generation Mode
2. AI Model
3. Image Upload
4. Prompt
5. Video Duration
6. Aspect Ratio
7. Generate Video button

Keep everything simple and easy to understand.

### Right Workspace

Display:

- Video preview
- Current generation status
- Recent generation history
- Download button
- Reuse settings button

On mobile devices, stack these sections vertically and use responsive navigation.

## 4. VIDEO GENERATION FEATURES

### Generation Mode

For the first version, implement only:

- Image to Video

Build the architecture so that additional generation modes can be added later without rebuilding the entire application.

Do not display unnecessary disabled modes in the initial version.

### AI Model Selector

Create a model dropdown.

For now, provide only one configurable model:

- Kling AI

Do not hardcode an unverified Kling model version.

The exact API model identifier should be configurable from the admin panel.

Make it possible to add additional models and providers in the future.

### Image Upload

Create a drag-and-drop image upload area with:

- Browse image button
- Image preview
- Replace image
- Remove image
- Upload progress
- File validation
- File size information

Support JPG, JPEG, PNG, and WebP where supported by the provider.

Preserve the original image aspect ratio. Do not stretch uploaded images.

Apply provider-specific file size and resolution limitations when a real API is connected.

### Prompt Editor

Create a large multiline prompt editor.

Include:

- Character counter
- Clear prompt
- Save Prompt button
- Saved Prompts selector
- Copy prompt

Do not impose an arbitrary prompt character limit unless required by the selected API model.

### Video Duration

Provide the following duration options in Simulation Mode:

- 5 seconds
- 10 seconds
- 15 seconds

In Live Mode, only enable durations officially supported by the configured API model.

Do not silently substitute unsupported durations.

### Aspect Ratio

Provide two aspect ratio options using visual selector cards:

- Landscape — 16:9
- Portrait — 9:16

Display a visual representation of each ratio.

If the configured image-to-video API derives the output ratio from the input image, clearly communicate this behavior and provide an optional crop preview when necessary.

Do not stretch the image.

### Generate Video

Create a prominent Generate Video button.

Before submitting:

- Validate the image.
- Validate the prompt.
- Validate selected settings.
- Verify API configuration in Live Mode.
- Prevent duplicate submissions.

Display clear generation statuses:

- Queued
- Processing
- Completed
- Failed

Video generation must be asynchronous and must not require the user to keep the browser tab open.

Do not show fake percentage-based progress in Live Mode if the provider does not return actual progress information.

## 5. SAVED PROMPT LIBRARY

Create a simple personal prompt library.

Users should be able to:

- Save a new prompt.
- Give the prompt a title.
- Add an optional category.
- Edit saved prompts.
- Delete saved prompts.
- Search prompts.
- Copy prompts.
- Apply a saved prompt directly to the generation editor.

Suggested categories:

- Camera Movement
- Cinematic
- Product Animation
- Character Animation
- Motion Graphics
- Screen Takeover
- Others

Allow users to create their own categories if this can be implemented simply.

Saved prompts must persist after logout or page refresh.

Each user's saved prompts should be private by default.

## 6. VIDEO PREVIEW

Create a dedicated video preview panel.

When no video is available, display a clean empty state.

When generating, display the current status with subtle loading animation.

When generation is complete, display:

- Video player
- Play and pause controls
- Fullscreen
- Download MP4
- Generation details
- Copy original prompt
- Reuse generation settings
- Generate Again

The preview must respect portrait and landscape aspect ratios.

## 7. GENERATION HISTORY

Create a simple gallery-style history page.

Each generation item should include:

- Thumbnail or input image preview, when available
- Video preview, when available
- Prompt
- AI model
- Duration
- Aspect ratio
- Date created
- Generation status

Available actions:

- Preview
- Download
- Reuse settings
- Copy prompt
- Delete history

Include search and simple filters.

Use pagination or lazy loading to keep the application lightweight.

Do not load every video simultaneously.

Clearly indicate when a previously generated video URL has expired.

## 8. STORAGE STRATEGY

Keep storage requirements as low as possible during the MVP phase.

### Database

Store lightweight persistent data:

- User accounts
- User roles
- Saved prompts
- Generation history metadata
- Provider task IDs
- Generation statuses
- Input and output URLs, where applicable
- Application settings

### Uploaded Images

Use temporary storage or direct provider upload where supported.

Only retain uploaded images for as long as necessary for successful API submission and processing.

Do not store large image files permanently by default.

Do not delete an input file while it is still required by an active generation job.

### Generated Videos

For the MVP, avoid automatically storing every generated video in permanent application storage.

Use the provider's returned video URL when available.

Allow users to preview and download completed videos.

Provide a secure download proxy if required by provider permissions or browser restrictions.

Provider video URLs may expire. Clearly notify users to download important videos.

Preserve generation metadata even after media URLs expire.

Do not promise permanent video history unless permanent storage has been configured.

Prepare the architecture for optional future object storage integrations such as Supabase Storage or Cloudflare R2.

Do not use GitHub as storage for uploaded images or generated videos.

## 9. AUTHENTICATION

This is a private application.

Users must log in before accessing any application features.

Create a simple, premium login page matching the application's visual identity.

Authentication requirements:

- Email or username
- Password
- Show/hide password
- Secure session management
- Logout
- Persistent login session
- No public registration

Use an established authentication solution compatible with the selected deployment environment.

Never store plaintext passwords.

Protect all private pages and backend endpoints.

### User Roles

Implement only two roles.

**Admin**

- Access all generation features.
- Manage users.
- Configure API credentials.
- Manage AI models.
- Monitor API connection.
- Configure Simulation Mode and Live Mode.
- View application activity.

**Member**

- Generate videos.
- Manage personal saved prompts.
- View personal generation history.
- Preview and download personal videos.

Members must not be able to view API credentials or access administrator settings.

Create the first administrator through a secure setup or environment-based initialization process.

Do not create publicly known default passwords.

## 10. ADMIN PANEL

The admin dashboard must be extremely simple.

Do not build a complicated enterprise administration system.

Create four main sections:

### Overview

Display:

- Total generations
- Completed generations
- Failed generations
- Active users
- API connection status
- Current application mode

### User Management

Allow administrators to:

- Add users
- Edit user information
- Reset user passwords securely
- Enable or disable users
- Assign roles
- Delete users with confirmation

### API Configuration

Create a user-friendly configuration form.

Fields:

- API Provider
- API Base URL
- API Key, or Access Key
- Secret Key, if required
- Default Model Identifier

Actions:

- Save Configuration
- Test Connection
- Update Credentials
- Remove Configuration

Display a clear connection status.

Never expose saved API secrets in the browser.

After saving, display credentials in masked format only.

All API requests must be performed through the secure backend.

Store credentials using an appropriate secret manager or encrypted server-side storage. Keep the encryption key separate from the encrypted credentials.

Never commit credentials to GitHub.

Test Connection should use a non-billable endpoint where available. If a connection test would require a paid generation, clearly notify the administrator before proceeding.

Do not allow arbitrary unsafe API endpoints.

### Application Settings

Include:

- Application name
- Simulation Mode / Live Mode
- Allow or disable video generation
- Temporary media retention settings, when applicable

Keep settings minimal.

## 11. SIMULATION MODE

Simulation Mode is mandatory for the initial MVP.

The application must work without real API credentials.

In Simulation Mode:

- Upload an image.
- Enter and save prompts.
- Select duration and aspect ratio.
- Submit a simulated generation job.
- Display simulated queued and processing states.
- Complete the generation using a bundled or legally reusable sample video.
- Preview and download the sample video.
- Save generation history.
- Test user authentication and admin workflows.

Clearly label the application and every simulated generation as SIMULATION MODE.

Do not claim that a sample video was generated by Kling AI.

Simulation Mode must never send requests to a paid generation API.

## 12. LIVE API INTEGRATION

Create a modular provider adapter architecture.

Prepare the Kling provider adapter with methods such as:

- validateConfiguration()
- testConnection()
- createVideoTask()
- getTaskStatus()
- getVideoResult()
- normalizeError()
- getSupportedCapabilities()

Before implementing the actual API integration, review the official documentation for the configured provider.

Do not invent endpoints, authentication methods, model identifiers, request parameters, or supported durations.

If using official Kling API credentials, implement the authentication mechanism required by its official documentation.

If using a third-party Kling API provider, keep its integration separate.

Handle:

- API authentication
- Task submission
- Task status polling or verified webhooks
- Completed generation
- Failed generation
- Rate limits
- Network errors
- Insufficient API balance
- Invalid input
- Expired media URLs

Persist task IDs so active generations can be recovered after page refresh or logout.

Use a durable status synchronization mechanism supported by the deployment environment. Do not depend on a browser tab or an unreliable in-memory background timer.

Prevent duplicate paid generation requests.

Do not display invented credit estimates or balance information.

## 13. TECHNICAL ARCHITECTURE

Choose the simplest full-stack architecture compatible with the actual deployment environment.

Preferred technologies, if supported:

- React
- TypeScript
- Tailwind CSS
- Lucide Icons
- Lightweight motion animations
- Secure server-side API routes
- Persistent database
- Established authentication solution

Use reusable components and a clean modular folder structure.

Avoid unnecessary dependencies.

Separate:

- Frontend UI
- Authentication
- Database
- API configuration
- Video provider integration
- Generation task management
- Storage adapter
- Simulation provider

Use clear loading, success, error, and empty states.

Ensure the application remains usable after refresh and redeployment.

## 14. CHATGPT SITES DEPLOYMENT

For the initial prototype, use ChatGPT Sites if the current environment supports it.

Before deploying, verify support for:

- Secure backend endpoints
- Persistent database
- Authentication
- Server-side secrets
- External API requests
- Temporary file uploads
- Asynchronous generation task management

If any of these capabilities are unavailable, do not implement insecure browser-side workarounds.

Instead:

- Deploy the safe Simulation Mode preview where supported.
- Clearly identify unavailable capabilities.
- Keep the full application portable to another hosting provider.

Do not lock the architecture to ChatGPT Sites.

Keep future migration to independent hosting straightforward.

## 15. GITHUB VERSION CONTROL

GitHub must be the single source of truth for the project.

If no repository exists, prepare a new private repository named:

ai-motion-studio

If an existing repository is provided, inspect it before modifying anything.

Create a dedicated development branch:

mvp/initial-simulation

Requirements:

- Clean Git history
- Meaningful commits
- README.md
- .gitignore
- .env.example with placeholder values only
- Database schema and migration instructions
- Local development instructions
- Deployment instructions
- Admin setup instructions
- API configuration instructions

Never commit:

- API credentials
- Passwords
- Private environment files
- Uploaded user images
- Generated videos
- Temporary media files

Do not merge into main or publish a production deployment without approval.

## 16. DEVELOPMENT PHASES

Complete the project in the following order.

### Phase 1 — UI and Simulation

- Build the visual design.
- Build the login page.
- Build the main generation studio.
- Build the video preview.
- Build the generation history.
- Build the saved prompt library.
- Implement the simulated generation workflow.

### Phase 2 — Backend

- Implement persistent database.
- Implement secure authentication.
- Implement user roles.
- Implement user management.
- Implement admin dashboard.
- Implement secure API configuration.
- Connect simulation jobs to persistent data.

### Phase 3 — API Readiness

- Prepare Kling API provider adapter.
- Prepare secure credentials management.
- Prepare real task submission and status synchronization according to verified provider documentation.
- Prepare error handling.
- Keep Live Mode disabled until credentials and integration are verified.

### Phase 4 — Testing and Preview

- Test desktop and mobile layouts.
- Test authentication and role permissions.
- Test image upload.
- Test saved prompt persistence.
- Test simulated video generation.
- Test generation history.
- Test video preview and download.
- Test API settings without exposing credentials.
- Test persistence after refresh.
- Check for security vulnerabilities and accidental secret exposure.
- Prepare the preview deployment.
- Commit changes to the development branch.

## 17. FINAL INSTRUCTIONS

Use the attached UI reference as the main visual direction.

Prioritize:

1. Simplicity
2. Premium visual design
3. Ease of use
4. Security
5. Low storage usage
6. Low operating costs
7. Portability
8. Future scalability

Do not add billing systems, subscriptions, public registration, social features, complex analytics, or unnecessary functionality.

Make the entire application understandable to a creative professional without a programming background.

Start by inspecting the current project and deployment environment. Then implement the working MVP in Simulation Mode.

Do not stop at creating a static UI mockup. All available controls and application workflows must be functional.

At the end, provide a simple implementation summary explaining:

- What has been completed.
- What is working.
- How to log in.
- How to add users.
- How to configure the API.
- How to enable Live Mode.
- Where data is stored.
- Which features remain limited by the hosting environment.
- GitHub repository and development branch status.

Keep Live Mode disabled and do not initiate any paid API generation without explicit approval.