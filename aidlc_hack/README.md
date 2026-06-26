# DyslearnAI — Voice-First Dyslexia Assessment & Training Platform

A voice-first, domain-personalized assessment and training platform for dyslexia.

## Tech Stack

- **Vite** + **React 19** + **TypeScript** (strict mode)
- **Tailwind CSS** v4 with custom theme (light/dark)
- **Framer Motion** for page transitions and animations
- **react-i18next** for internationalization
- **Vitest** + **fast-check** for testing (PBT included)
- **Atkinson Hyperlegible** as primary dyslexia-friendly font

## Getting Started

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Run tests
npm run test

# Type check
npx tsc --noEmit
```

## Project Structure

```
src/
├── components/       # Shared UI components
│   └── ui/          # Base primitives (Button, Input)
├── pages/           # Route-level page components
│   ├── landing/
│   ├── auth/
│   ├── domains/
│   ├── onboarding/
│   ├── assessment/
│   └── session-complete/
├── providers/       # React Context providers (Auth, Session, Theme)
├── hooks/           # Custom hooks (useAuth, useSession, useRecording)
├── services/        # Service modules (auth, audio, sentences, i18n, theme)
├── mocks/           # Mock data (users, domains, sentences)
├── locales/         # i18n translation files
├── types/           # TypeScript type definitions
├── lib/             # Utilities (cn, validators, route helpers)
├── layouts/         # Layout components (AppShell, NavBar)
└── __tests__/       # Property-based and unit tests
```

## Key Features

- **Dual theme** — Light (children) / Dark (adults), auto-switches on user type
- **Voice recording** — MediaRecorder API with waveform visualization
- **File upload fallback** — for unsupported browsers
- **Word highlighting** — sequential highlight per mock timestamps
- **12 domain cards** — animated selection with hover effects
- **Route transitions** — directional slide animations
- **i18n ready** — all strings externalized, multi-language support
- **Accessibility** — WCAG 2.1 AA target, 44px+ tap targets, Atkinson Hyperlegible, ARIA labels

## Mock Credentials

| Email | Password | Notes |
|-------|----------|-------|
| child@example.com | Password1 | Pre-set as child user |
| adult@example.com | Password1 | Pre-set as adult user |
| test@example.com | TestPass1 | No user type set |

## License

Private
