# E-Learning Platform Design System & Responsive Layout Specification
**Version:** 1.0  
**Last Updated:** 2026-09-20  
**Platform:** Modern E-Learning Platform

---

## Table of Contents
1. [Design Philosophy](#design-philosophy)
2. [Color System & Themes](#color-system--themes)
3. [Typography System](#typography-system)
4. [Spacing & Layout](#spacing--layout)
5. [Component Library](#component-library)
6. [Responsive Breakpoints](#responsive-breakpoints)
7. [Navigation Architecture](#navigation-architecture)
8. [Page Specifications](#page-specifications)
9. [Animation & Micro-interactions](#animation--micro-interactions)
10. [Accessibility Standards](#accessibility-standards)

---

## Design Philosophy

### Core Principles
- **Content-First Design**: Learning materials take precedence; UI elements enhance rather than distract
- **Progressive Disclosure**: Complex information revealed incrementally to reduce cognitive load
- **Seamless Transitions**: Theme switching and state changes feel instantaneous and natural
- **2026 Aesthetic**: Modern glassmorphism, subtle depth, and clean lines without being trendy

### Visual Language
- **Sophisticated Minimalism**: Clean interfaces with purposeful details
- **High Contrast**: WCAG AAA compliant text ratios (7:1 minimum)
- **Micro-Accents**: Subtle color highlights for interactive states
- **Glassmorphism**: Subtle blur effects for depth without overwhelming content

---

## Color System & Themes

### Light Theme Palette

#### Primary Colors
```css
--primary-50: #EEF2FF;
--primary-100: #E0E7FF;
--primary-200: #C7D2FE;
--primary-300: #A5B4FC;
--primary-400: #818CF8;
--primary-500: #6366F1;  /* Main brand color */
--primary-600: #4F46E5;
--primary-700: #4338CA;
--primary-800: #3730A3;
--primary-900: #312E81;
```

#### Secondary Colors
```css
--secondary-50: #F0F9FF;
--secondary-100: #E0F2FE;
--secondary-200: #BAE6FD;
--secondary-300: #7DD3FC;
--secondary-400: #38BDF8;
--secondary-500: #0EA5E9;  /* Accent color */
--secondary-600: #0284C7;
--secondary-700: #0369A1;
--secondary-800: #075985;
--secondary-900: #0C4A6E;
```

#### Neutral Colors
```css
--neutral-50: #FAFAFA;
--neutral-100: #F5F5F5;
--neutral-200: #E5E5E5;
--neutral-300: #D4D4D4;
--neutral-400: #A3A3A3;
--neutral-500: #737373;
--neutral-600: #525252;
--neutral-700: #404040;
--neutral-800: #262626;
--neutral-900: #171717;
```

#### Semantic Colors
```css
--success-50: #ECFDF5;
--success-500: #10B981;
--success-700: #047857;

--warning-50: #FFFBEB;
--warning-500: #F59E0B;
--warning-700: #B45309;

--error-50: #FEF2F2;
--error-500: #EF4444;
--error-700: #B91C1C;

--info-50: #EFF6FF;
--info-500: #3B82F6;
--info-700: #1D4ED8;
```

### Dark Theme Palette

#### Primary Colors
```css
--primary-50: #312E81;
--primary-100: #3730A3;
--primary-200: #4338CA;
--primary-300: #4F46E5;
--primary-400: #6366F1;
--primary-500: #818CF8;  /* Main brand color (lighter for dark mode) */
--primary-600: #A5B4FC;
--primary-700: #C7D2FE;
--primary-800: #E0E7FF;
--primary-900: #EEF2FF;
```

#### Background Colors
```css
--bg-primary: #0A0A0B;
--bg-secondary: #141416;
--bg-tertiary: #1C1C1E;
--bg-elevated: #252528;
--bg-overlay: rgba(0, 0, 0, 0.75);
```

#### Surface Colors
```css
--surface-1: #1C1C1E;
--surface-2: #252528;
--surface-3: #2C2C2E;
--surface-4: #3A3A3C;
```

#### Text Colors
```css
--text-primary: #FFFFFF;
--text-secondary: #A1A1A6;
--text-tertiary: #636366;
--text-inverse: #000000;
```

### Glassmorphism System
```css
--glass-bg: rgba(255, 255, 255, 0.08);
--glass-border: rgba(255, 255, 255, 0.12);
--glass-blur: 20px;
--glass-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
```

### Theme Implementation Guidelines

#### Theme Toggle Component
- **Position**: Fixed top-right or in user menu
- **Animation**: Smooth color transition (300ms ease)
- **Iconography**: Sun/Moon with subtle glow effect
- **Storage**: LocalStorage + server preference sync
- **Default**: System preference, fallback to light mode

#### Theme Transition Classes
```css
.theme-transition {
  transition: background-color 300ms ease,
              color 300ms ease,
              border-color 300ms ease,
              box-shadow 300ms ease;
}
```

---

## Typography System

### Font Stack
```css
--font-primary: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
--font-mono: 'JetBrains Mono', 'Fira Code', monospace;
--font-display: 'Inter', sans-serif;
```

### Type Scale

#### Headings
```css
--text-display-xl: 4.5rem / 5rem;    /* 72px / 80px - Hero titles */
--text-display-lg: 3.75rem / 4.25rem; /* 60px / 68px - Page titles */
--text-display-md: 3rem / 3.5rem;    /* 48px / 56px - Section headers */
--text-display-sm: 2.25rem / 2.75rem; /* 36px / 44px - Card titles */

--text-h1: 2rem / 2.5rem;            /* 32px / 40px */
--text-h2: 1.75rem / 2.25rem;        /* 28px / 36px */
--text-h3: 1.5rem / 2rem;            /* 24px / 32px */
--text-h4: 1.25rem / 1.75rem;        /* 20px / 28px */
--text-h5: 1.125rem / 1.625rem;      /* 18px / 26px */
--text-h6: 1rem / 1.5rem;            /* 16px / 24px */
```

#### Body Text
```css
--text-lg: 1.125rem / 1.75rem;       /* 18px / 28px - Emphasized body */
--text-base: 1rem / 1.625rem;        /* 16px / 26px - Default body */
--text-sm: 0.875rem / 1.5rem;        /* 14px / 24px - Secondary text */
--text-xs: 0.75rem / 1.25rem;        /* 12px / 20px - Captions, labels */
```

#### Font Weights
```css
--font-light: 300;
--font-regular: 400;
--font-medium: 500;
--font-semibold: 600;
--font-bold: 700;
--font-extrabold: 800;
```

### Typography Usage Guidelines

#### Hierarchy
- **H1**: Page titles, one per page
- **H2**: Major section headers
- **H3**: Subsection headers, card titles
- **H4**: Component titles
- **H5-H6**: Minor headers, labels

#### Readability
- **Line Height**: 1.5-1.75 for body text (optimal for long-form content)
- **Line Length**: 60-75 characters per line (400-600px max width)
- **Paragraph Spacing**: 1.5rem between paragraphs
- **Letter Spacing**: -0.01em for body text, 0 for headings

---

## Spacing & Layout

### Spacing Scale
```css
--space-0: 0;
--space-1: 0.25rem;   /* 4px */
--space-2: 0.5rem;    /* 8px */
--space-3: 0.75rem;   /* 12px */
--space-4: 1rem;      /* 16px */
--space-5: 1.25rem;   /* 20px */
--space-6: 1.5rem;    /* 24px */
--space-8: 2rem;      /* 32px */
--space-10: 2.5rem;   /* 40px */
--space-12: 3rem;     /* 48px */
--space-16: 4rem;     /* 64px */
--space-20: 5rem;     /* 80px */
--space-24: 6rem;     /* 96px */
--space-32: 8rem;     /* 128px */
```

### Container System
```css
--container-sm: 640px;
--container-md: 768px;
--container-lg: 1024px;
--container-xl: 1280px;
--container-2xl: 1536px;
```

### Grid System
```css
--grid-cols-1: 1;
--grid-cols-2: 2;
--grid-cols-3: 3;
--grid-cols-4: 4;
--grid-cols-6: 6;
--grid-cols-12: 12;

--grid-gap-sm: 1rem;
--grid-gap-md: 1.5rem;
--grid-gap-lg: 2rem;
--grid-gap-xl: 3rem;
```

### Layout Patterns

#### Content-First Layout
- **Max Width**: 1200px for main content
- **Sidebar Width**: 280px (collapsed: 72px)
- **Header Height**: 64px
- **Footer Height**: 80px

#### Card Grid
- **Mobile**: 1 column
- **Tablet**: 2 columns
- **Desktop**: 3 columns
- **Large Desktop**: 4 columns

---

## Component Library

### Buttons

#### Primary Button
```css
.btn-primary {
  background: var(--primary-500);
  color: white;
  padding: 0.75rem 1.5rem;
  border-radius: 0.5rem;
  font-weight: 500;
  transition: all 200ms ease;
  box-shadow: 0 4px 6px rgba(99, 102, 241, 0.2);
}

.btn-primary:hover {
  background: var(--primary-600);
  transform: translateY(-1px);
  box-shadow: 0 6px 12px rgba(99, 102, 241, 0.3);
}

.btn-primary:active {
  transform: translateY(0);
}
```

#### Secondary Button
```css
.btn-secondary {
  background: transparent;
  color: var(--primary-500);
  padding: 0.75rem 1.5rem;
  border-radius: 0.5rem;
  border: 1px solid var(--primary-500);
  font-weight: 500;
  transition: all 200ms ease;
}

.btn-secondary:hover {
  background: var(--primary-50);
  border-color: var(--primary-600);
}
```

#### Ghost Button
```css
.btn-ghost {
  background: transparent;
  color: var(--text-primary);
  padding: 0.75rem 1.5rem;
  border-radius: 0.5rem;
  font-weight: 500;
  transition: all 200ms ease;
}

.btn-ghost:hover {
  background: var(--bg-tertiary);
}
```

### Cards

#### Base Card
```css
.card {
  background: var(--surface-1);
  border-radius: 1rem;
  padding: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  transition: all 300ms ease;
  border: 1px solid var(--glass-border);
}

.card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
}
```

#### Glass Card
```css
.card-glass {
  background: var(--glass-bg);
  backdrop-filter: blur(var(--glass-blur));
  border-radius: 1rem;
  padding: 1.5rem;
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
}
```

### Progress Bars

#### Linear Progress
```css
.progress-bar {
  height: 8px;
  background: var(--bg-tertiary);
  border-radius: 4px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary-500), var(--secondary-500));
  border-radius: 4px;
  transition: width 500ms ease;
}
```

#### Circular Progress
```css
.progress-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  background: conic-gradient(
    var(--primary-500) var(--progress),
    var(--bg-tertiary) 0
  );
  display: flex;
  align-items: center;
  justify-content: center;
}

.progress-circle::before {
  content: '';
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: var(--surface-1);
}
```

### Input Fields

#### Text Input
```css
.input {
  width: 100%;
  padding: 0.75rem 1rem;
  border: 1px solid var(--neutral-300);
  border-radius: 0.5rem;
  font-size: 1rem;
  transition: all 200ms ease;
  background: var(--surface-1);
  color: var(--text-primary);
}

.input:focus {
  outline: none;
  border-color: var(--primary-500);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}

.input::placeholder {
  color: var(--text-tertiary);
}
```

### Badges

#### Status Badge
```css
.badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.badge-success {
  background: var(--success-50);
  color: var(--success-700);
}

.badge-warning {
  background: var(--warning-50);
  color: var(--warning-700);
}

.badge-error {
  background: var(--error-50);
  color: var(--error-700);
}
```

### Modals

#### Base Modal
```css
.modal-overlay {
  position: fixed;
  inset: 0;
  background: var(--bg-overlay);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  animation: fadeIn 200ms ease;
}

.modal-content {
  background: var(--surface-1);
  border-radius: 1rem;
  max-width: 600px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 25px 50px rgba(0, 0, 0, 0.25);
  animation: slideUp 300ms ease;
}
```

---

## Responsive Breakpoints

### Breakpoint System
```css
--breakpoint-xs: 375px;   /* Extra small phones */
--breakpoint-sm: 640px;   /* Small phones */
--breakpoint-md: 768px;   /* Tablets */
--breakpoint-lg: 1024px;  /* Small desktops */
--breakpoint-xl: 1280px;  /* Desktops */
--breakpoint-2xl: 1536px; /* Large desktops */
```

### Mobile-First Approach
- **Default**: Mobile styles (375px+)
- **md**: Tablet enhancements (768px+)
- **lg**: Desktop layouts (1024px+)
- **xl**: Large desktop optimizations (1280px+)

### Responsive Patterns

#### Container Queries
```css
@container (min-width: 400px) {
  /* Card-specific responsive behavior */
}

@container (min-width: 600px) {
  /* Component-specific enhancements */
}
```

#### Fluid Typography
```css
text-size: clamp(1rem, 2.5vw, 1.25rem);
```

---

## Navigation Architecture

### Desktop Navigation

#### Sidebar Structure
```css
.sidebar {
  width: 280px;
  height: 100vh;
  background: var(--surface-1);
  border-right: 1px solid var(--glass-border);
  position: fixed;
  left: 0;
  top: 0;
  transition: width 300ms ease;
  z-index: 100;
}

.sidebar.collapsed {
  width: 72px;
}

.sidebar-toggle {
  position: absolute;
  right: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 24px;
  background: var(--primary-500);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: transform 300ms ease;
}

.sidebar.collapsed .sidebar-toggle {
  transform: translateY(-50%) rotate(180deg);
}
```

#### Navigation Items
```css
.nav-item {
  display: flex;
  align-items: center;
  padding: 0.75rem 1rem;
  border-radius: 0.5rem;
  color: var(--text-secondary);
  transition: all 200ms ease;
  margin: 0.25rem 0.5rem;
}

.nav-item:hover {
  background: var(--bg-tertiary);
  color: var(--text-primary);
}

.nav-item.active {
  background: var(--primary-500);
  color: white;
}

.nav-item-icon {
  width: 24px;
  height: 24px;
  margin-right: 0.75rem;
  flex-shrink: 0;
}

.sidebar.collapsed .nav-item-text {
  display: none;
}

.sidebar.collapsed .nav-item {
  justify-content: center;
  padding: 0.75rem;
}

.sidebar.collapsed .nav-item-icon {
  margin-right: 0;
}
```

#### Breadcrumbs
```css
.breadcrumbs {
  display: flex;
  align-items: center;
  padding: 1rem 1.5rem;
  background: var(--surface-1);
  border-bottom: 1px solid var(--glass-border);
}

.breadcrumb-item {
  color: var(--text-secondary);
  font-size: 0.875rem;
  transition: color 200ms ease;
}

.breadcrumb-item:hover {
  color: var(--primary-500);
}

.breadcrumb-separator {
  margin: 0 0.5rem;
  color: var(--text-tertiary);
}

.breadcrumb-item:last-child {
  color: var(--text-primary);
  font-weight: 500;
}
```

### Mobile Navigation

#### Mobile Drawer
```css
.mobile-drawer {
  position: fixed;
  inset: 0;
  background: var(--bg-overlay);
  z-index: 1000;
  opacity: 0;
  visibility: hidden;
  transition: all 300ms ease;
}

.mobile-drawer.open {
  opacity: 1;
  visibility: visible;
}

.mobile-drawer-content {
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  width: 280px;
  max-width: 85vw;
  background: var(--surface-1);
  transform: translateX(-100%);
  transition: transform 300ms ease;
  box-shadow: 4px 0 24px rgba(0, 0, 0, 0.3);
}

.mobile-drawer.open .mobile-drawer-content {
  transform: translateX(0);
}
```

#### Mobile Header
```css
.mobile-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 64px;
  background: var(--surface-1);
  border-bottom: 1px solid var(--glass-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 1rem;
  z-index: 50;
}

.mobile-menu-button {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: 0.5rem;
  cursor: pointer;
  transition: background 200ms ease;
}

.mobile-menu-button:active {
  background: var(--bg-tertiary);
}
```

#### Touch Targets
```css
/* Minimum touch target size: 44x44px */
.touch-target {
  min-width: 44px;
  min-height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
}
```

---

## Page Specifications

### Dashboard / Home Page

#### Layout Structure
```
┌─────────────────────────────────────────────────┐
│ Header (64px)                                   │
├──────────┬──────────────────────────────────────┤
│ Sidebar  │ Main Content                         │
│ (280px)  │                                      │
│          │ ┌──────────────────────────────────┐ │
│          │ │ Hero Banner - Continue Watching  │ │
│          │ │ (Video preview + progress)       │ │
│          │ └──────────────────────────────────┘ │
│          │                                      │
│          │ ┌──────────────────────────────────┐ │
│          │ │ Quick Stats (4 cards)            │ │
│          │ │ - Courses enrolled               │ │
│          │ │ - Completion rate               │ │
│          │ │ - Learning streak                │ │
│          │ │ - Time spent                     │ │
│          │ └──────────────────────────────────┘ │
│          │                                      │
│          │ ┌──────────────────────────────────┐ │
│          │ │ Recommended Learning Paths        │ │
│          │ │ (Horizontal scroll cards)        │ │
│          │ └──────────────────────────────────┘ │
│          │                                      │
│          │ ┌──────────────────────────────────┐ │
│          │ │ Continue Learning (Grid)          │ │
│          │ │ (Course cards with progress)     │ │
│          │ └──────────────────────────────────┘ │
└──────────┴──────────────────────────────────────┘
```

#### Hero Banner Component
```css
.hero-banner {
  background: linear-gradient(135deg, var(--primary-600), var(--secondary-600));
  border-radius: 1rem;
  padding: 2rem;
  color: white;
  position: relative;
  overflow: hidden;
  min-height: 300px;
  display: flex;
  align-items: center;
}

.hero-banner::before {
  content: '';
  position: absolute;
  inset: 0;
  background: url('pattern.svg');
  opacity: 0.1;
}

.hero-content {
  position: relative;
  z-index: 1;
  flex: 1;
}

.hero-thumbnail {
  width: 320px;
  height: 180px;
  border-radius: 0.75rem;
  background: var(--bg-tertiary);
  position: relative;
  overflow: hidden;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3);
}

.hero-progress {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: rgba(255, 255, 255, 0.3);
}

.hero-progress-fill {
  height: 100%;
  background: white;
  transition: width 500ms ease;
}
```

#### Quick Stats Cards
```css
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.5rem;
  margin: 2rem 0;
}

.stat-card {
  background: var(--surface-1);
  border-radius: 1rem;
  padding: 1.5rem;
  border: 1px solid var(--glass-border);
  transition: all 300ms ease;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
}

.stat-value {
  font-size: 2rem;
  font-weight: 700;
  color: var(--primary-500);
  line-height: 1;
}

.stat-label {
  font-size: 0.875rem;
  color: var(--text-secondary);
  margin-top: 0.5rem;
}

.stat-trend {
  display: flex;
  align-items: center;
  font-size: 0.75rem;
  margin-top: 0.75rem;
}

.stat-trend.positive {
  color: var(--success-500);
}

.stat-trend.negative {
  color: var(--error-500);
}
```

#### Course Cards
```css
.course-card {
  background: var(--surface-1);
  border-radius: 1rem;
  overflow: hidden;
  border: 1px solid var(--glass-border);
  transition: all 300ms ease;
}

.course-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
}

.course-thumbnail {
  width: 100%;
  height: 180px;
  background: var(--bg-tertiary);
  position: relative;
  overflow: hidden;
}

.course-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 500ms ease;
}

.course-card:hover .course-thumbnail img {
  transform: scale(1.05);
}

.course-progress-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 1rem;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
}

.course-content {
  padding: 1.25rem;
}

.course-title {
  font-size: 1.125rem;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 0.5rem;
}

.course-meta {
  display: flex;
  align-items: center;
  gap: 1rem;
  font-size: 0.875rem;
  color: var(--text-secondary);
}

.course-progress-bar {
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  margin-top: 1rem;
  overflow: hidden;
}

.course-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary-500), var(--secondary-500));
  border-radius: 2px;
  transition: width 500ms ease;
}
```

### Course Learning View

#### Layout Structure
```
┌─────────────────────────────────────────────────┐
│ Header (64px) - Course title + progress        │
├─────────────────────────────────────────────────┤
│ ┌──────────────────┬──────────────────────────┐ │
│ │ Lesson Tree      │ Video Player + Content  │ │
│ │ (280px)          │                          │ │
│ │                  │ ┌──────────────────────┐ │ │
│ │                  │ │ Video Player          │ │ │
│ │                  │ │ (16:9 aspect)         │ │ │
│ │                  │ │ + Watermark overlay   │ │ │
│ │                  │ └──────────────────────┘ │ │
│ │                  │                          │ │
│ │                  │ ┌──────────────────────┐ │ │
│ │                  │ │ Tabs: Notes | Resources│ │ │
│ │                  │ └──────────────────────┘ │ │
│ │                  │                          │ │
│ │                  │ ┌──────────────────────┐ │ │
│ │                  │ │ Tab Content          │ │ │
│ │                  │ └──────────────────────┘ │ │
│ └──────────────────┴──────────────────────────┘ │
└─────────────────────────────────────────────────┘
```

#### Video Player Container
```css
.video-player-container {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: var(--bg-primary);
  border-radius: 1rem;
  overflow: hidden;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}

.video-player {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.watermark-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.03;
  animation: watermarkPulse 10s ease-in-out infinite;
}

.watermark-text {
  font-size: 3rem;
  font-weight: 700;
  color: var(--text-primary);
  transform: rotate(-15deg);
  white-space: nowrap;
}

@keyframes watermarkPulse {
  0%, 100% { opacity: 0.03; }
  50% { opacity: 0.05; }
}
```

#### Lesson Navigation Tree
```css
.lesson-tree {
  width: 280px;
  background: var(--surface-1);
  border-right: 1px solid var(--glass-border);
  height: calc(100vh - 64px);
  overflow-y: auto;
  padding: 1rem;
}

.lesson-section {
  margin-bottom: 1.5rem;
}

.lesson-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.75rem;
  border-radius: 0.5rem;
  cursor: pointer;
  transition: background 200ms ease;
}

.lesson-section-header:hover {
  background: var(--bg-tertiary);
}

.lesson-section-title {
  font-weight: 600;
  color: var(--text-primary);
}

.lesson-section-icon {
  transition: transform 300ms ease;
}

.lesson-section.expanded .lesson-section-icon {
  transform: rotate(180deg);
}

.lesson-item {
  display: flex;
  align-items: center;
  padding: 0.75rem 1rem;
  border-radius: 0.5rem;
  margin: 0.25rem 0;
  cursor: pointer;
  transition: all 200ms ease;
}

.lesson-item:hover {
  background: var(--bg-tertiary);
}

.lesson-item.active {
  background: var(--primary-500);
  color: white;
}

.lesson-item.completed {
  color: var(--success-500);
}

.lesson-item.completed .lesson-item-icon {
  background: var(--success-500);
}

.lesson-item-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--bg-tertiary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 0.75rem;
  flex-shrink: 0;
}

.lesson-item-duration {
  margin-left: auto;
  font-size: 0.75rem;
  color: var(--text-tertiary);
}
```

#### Tabbed Content Area
```css
.tabs-container {
  background: var(--surface-1);
  border-radius: 1rem;
  margin-top: 1.5rem;
  overflow: hidden;
  border: 1px solid var(--glass-border);
}

.tabs-header {
  display: flex;
  border-bottom: 1px solid var(--glass-border);
  background: var(--surface-2);
}

.tab-button {
  padding: 1rem 1.5rem;
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--text-secondary);
  font-weight: 500;
  cursor: pointer;
  transition: all 200ms ease;
}

.tab-button:hover {
  color: var(--text-primary);
  background: var(--bg-tertiary);
}

.tab-button.active {
  color: var(--primary-500);
  border-bottom-color: var(--primary-500);
}

.tab-content {
  padding: 1.5rem;
  min-height: 200px;
}

.tab-panel {
  display: none;
  animation: fadeIn 300ms ease;
}

.tab-panel.active {
  display: block;
}
```

### Account & Security Settings

#### Layout Structure
```
┌─────────────────────────────────────────────────┐
│ Header (64px) - Settings title                 │
├──────────┬──────────────────────────────────────┤
│ Sidebar  │ Main Content                         │
│ (280px)  │                                      │
│          │ ┌──────────────────────────────────┐ │
│          │ │ Active Sessions                  │ │
│          │ │ ┌──────────────────────────────┐ │ │
│          │ │ │ Device 1 - Current Session   │ │ │
│          │ │ │ Chrome on Windows            │ │ │
│          │ │ │ IP: 192.168.1.100            │ │ │
│          │ │ │ Last active: Now            │ │ │
│          │ │ └──────────────────────────────┘ │ │
│          │ │ ┌──────────────────────────────┐ │ │
│          │ │ │ Device 2 - iPhone            │ │ │
│          │ │ │ Safari on iOS                │ │ │
│          │ │ │ IP: 10.0.0.45                │ │ │
│          │ │ │ Last active: 2 hours ago     │ │
│          │ │ │ [Revoke Session]             │ │ │
│          │ │ └──────────────────────────────┘ │ │
│          │ └──────────────────────────────────┘ │
│          │                                      │
│          │ ┌──────────────────────────────────┐ │
│          │ │ Security Settings                │ │
│          │ │ - 2FA toggle                     │ │
│          │ │ - Password change               │ │
│          │ │ - Login notifications           │ │
│          │ └──────────────────────────────────┘ │
└──────────┴──────────────────────────────────────┘
```

#### Session Card Component
```css
.session-card {
  background: var(--surface-1);
  border-radius: 1rem;
  padding: 1.5rem;
  border: 1px solid var(--glass-border);
  margin-bottom: 1rem;
  transition: all 300ms ease;
}

.session-card.current {
  border-color: var(--primary-500);
  background: rgba(99, 102, 241, 0.05);
}

.session-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1rem;
}

.session-device-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.session-device-icon {
  width: 48px;
  height: 48px;
  border-radius: 0.75rem;
  background: var(--bg-tertiary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
}

.session-device-name {
  font-weight: 600;
  color: var(--text-primary);
}

.session-browser-info {
  font-size: 0.875rem;
  color: var(--text-secondary);
}

.session-details {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
  padding: 1rem;
  background: var(--bg-tertiary);
  border-radius: 0.5rem;
}

.session-detail {
  display: flex;
  flex-direction: column;
}

.session-detail-label {
  font-size: 0.75rem;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 0.25rem;
}

.session-detail-value {
  font-size: 0.875rem;
  color: var(--text-secondary);
  font-family: var(--font-mono);
}

.session-current-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.75rem;
  background: var(--success-50);
  color: var(--success-700);
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 600;
}

.session-actions {
  margin-top: 1rem;
  display: flex;
  justify-content: flex-end;
}

.revoke-button {
  padding: 0.5rem 1rem;
  background: var(--error-50);
  color: var(--error-700);
  border: 1px solid var(--error-200);
  border-radius: 0.5rem;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 200ms ease;
}

.revoke-button:hover {
  background: var(--error-100);
  border-color: var(--error-300);
}
```

#### Security Settings Toggle
```css
.security-setting {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  background: var(--surface-1);
  border-radius: 1rem;
  border: 1px solid var(--glass-border);
  margin-bottom: 1rem;
}

.security-setting-info {
  flex: 1;
}

.security-setting-title {
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 0.25rem;
}

.security-setting-description {
  font-size: 0.875rem;
  color: var(--text-secondary);
}

.toggle-switch {
  position: relative;
  width: 48px;
  height: 28px;
  background: var(--bg-tertiary);
  border-radius: 14px;
  cursor: pointer;
  transition: background 300ms ease;
}

.toggle-switch.active {
  background: var(--primary-500);
}

.toggle-switch::after {
  content: '';
  position: absolute;
  top: 2px;
  left: 2px;
  width: 24px;
  height: 24px;
  background: white;
  border-radius: 50%;
  transition: transform 300ms ease;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.toggle-switch.active::after {
  transform: translateX(20px);
}
```

---

## Animation & Micro-interactions

### Animation Timing
```css
--duration-instant: 100ms;
--duration-fast: 200ms;
--duration-normal: 300ms;
--duration-slow: 500ms;
--duration-slower: 700ms;

--ease-default: cubic-bezier(0.4, 0, 0.2, 1);
--ease-in: cubic-bezier(0.4, 0, 1, 1);
--ease-out: cubic-bezier(0, 0, 0.2, 1);
--ease-bounce: cubic-bezier(0.68, -0.55, 0.265, 1.55);
```

### Key Animations

#### Fade In
```css
@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
```

#### Slide Up
```css
@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
```

#### Scale In
```css
@keyframes scaleIn {
  from {
    opacity: 0;
    transform: scale(0.95);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}
```

#### Pulse
```css
@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
```

### Scroll-Triggered Animations
```css
.scroll-reveal {
  opacity: 0;
  transform: translateY(30px);
  transition: all 600ms var(--ease-out);
}

.scroll-reveal.visible {
  opacity: 1;
  transform: translateY(0);
}

.scroll-reveal-delay-1 {
  transition-delay: 100ms;
}

.scroll-reveal-delay-2 {
  transition-delay: 200ms;
}

.scroll-reveal-delay-3 {
  transition-delay: 300ms;
}
```

### Hover Micro-interactions

#### Button Hover
```css
.btn-hover-effect {
  position: relative;
  overflow: hidden;
}

.btn-hover-effect::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 50%;
  transform: translate(-50%, -50%);
  transition: width 600ms var(--ease-out),
              height 600ms var(--ease-out);
}

.btn-hover-effect:hover::before {
  width: 300px;
  height: 300px;
}
```

#### Card Hover
```css
.card-hover-effect {
  transition: all 300ms var(--ease-out);
}

.card-hover-effect:hover {
  transform: translateY(-8px);
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.2);
}
```

#### Link Hover
```css
.link-hover-effect {
  position: relative;
  color: var(--primary-500);
  text-decoration: none;
}

.link-hover-effect::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 0;
  height: 2px;
  background: var(--primary-500);
  transition: width 300ms var(--ease-out);
}

.link-hover-effect:hover::after {
  width: 100%;
}
```

---

## Accessibility Standards

### WCAG 2.1 Level AA Compliance

#### Color Contrast
- **Normal Text**: 4.5:1 minimum contrast ratio
- **Large Text**: 3:1 minimum contrast ratio
- **UI Components**: 3:1 minimum contrast ratio
- **Focus Indicators**: 3:1 minimum contrast ratio

#### Focus States
```css
:focus-visible {
  outline: 2px solid var(--primary-500);
  outline-offset: 2px;
}

button:focus-visible,
a:focus-visible,
input:focus-visible,
select:focus-visible {
  outline: 2px solid var(--primary-500);
  outline-offset: 2px;
}
```

#### Keyboard Navigation
- **Tab Order**: Logical left-to-right, top-to-bottom
- **Skip Links**: "Skip to main content" link available
- **Escape Key**: Closes modals, drawers, dropdowns
- **Enter/Space**: Activates buttons and links

#### Screen Reader Support
```html
<!-- Semantic HTML -->
<nav aria-label="Main navigation">
<main role="main">
<section aria-labelledby="section-title">
<button aria-label="Close modal">

<!-- Live Regions -->
<div aria-live="polite" aria-atomic="true">
<div aria-live="assertive" aria-atomic="true">

<!-- Descriptive Labels -->
<input aria-label="Email address">
<button aria-describedby="button-help-text">
```

#### Reduced Motion
```css
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

### Touch Accessibility
- **Minimum Touch Target**: 44x44px
- **Spacing**: At least 8px between touch targets
- **Gesture Alternatives**: All gestures have button alternatives
- **No Traps**: No unintended zoom or scroll behaviors

---

## Implementation Notes

### CSS Architecture
- **Methodology**: BEM (Block Element Modifier) naming convention
- **Organization**: Component-based CSS modules
- **Variables**: CSS custom properties for theming
- **Optimization**: Critical CSS inline, async CSS loading

### JavaScript Requirements
- **Theme Switching**: LocalStorage + API sync
- **Responsive Navigation**: Mobile drawer with backdrop
- **Scroll Animations**: Intersection Observer API
- **Video Player**: Custom controls + watermarking
- **Session Management**: Real-time updates via WebSocket

### Performance Targets
- **First Contentful Paint**: < 1.5s
- **Largest Contentful Paint**: < 2.5s
- **Time to Interactive**: < 3.5s
- **Cumulative Layout Shift**: < 0.1

### Browser Support
- **Chrome**: Last 2 versions
- **Firefox**: Last 2 versions
- **Safari**: Last 2 versions
- **Edge**: Last 2 versions
- **Mobile Safari**: iOS 14+
- **Chrome Mobile**: Android 10+

---

## Design Tokens Reference

### Complete Token List
```css
/* Colors */
--primary-50 to --primary-900
--secondary-50 to --secondary-900
--neutral-50 to --neutral-900
--success-50, --success-500, --success-700
--warning-50, --warning-500, --warning-700
--error-50, --error-500, --error-700
--info-50, --info-500, --info-700

/* Backgrounds */
--bg-primary, --bg-secondary, --bg-tertiary, --bg-elevated, --bg-overlay

/* Surfaces */
--surface-1, --surface-2, --surface-3, --surface-4

/* Text */
--text-primary, --text-secondary, --text-tertiary, --text-inverse

/* Typography */
--font-primary, --font-mono, --font-display
--text-display-xl to --text-h6
--text-lg, --text-base, --text-sm, --text-xs
--font-light to --font-extrabold

/* Spacing */
--space-0 to --space-32

/* Layout */
--container-sm to --container-2xl
--grid-cols-1 to --grid-cols-12
--grid-gap-sm to --grid-gap-xl

/* Breakpoints */
--breakpoint-xs to --breakpoint-2xl

/* Animation */
--duration-instant to --duration-slower
--ease-default, --ease-in, --ease-out, --ease-bounce

/* Glassmorphism */
--glass-bg, --glass-border, --glass-blur, --glass-shadow
```

---

## Future Considerations

### Scalability
- **Design Tokens**: Centralized token management system
- **Component Variants**: Extended component library
- **Documentation**: Interactive component playground
- **Design Ops**: Automated design sync with development

### Internationalization
- **RTL Support**: Right-to-left layout adaptations
- **Font Loading**: Optimized font loading for multiple languages
- **Text Expansion**: Layout accommodations for longer text
- **Cultural Adaptations**: Region-specific design considerations

### Advanced Features
- **Personalization**: AI-driven UI adaptations
- **Voice Interfaces**: Voice command integration
- **Augmented Reality**: AR learning experiences
- **Biometric Authentication**: Fingerprint/Face ID integration

---

## Conclusion

This design system provides a comprehensive foundation for building a modern, accessible, and visually appealing e-learning platform. The system emphasizes:

1. **Seamless Theme Support**: Sophisticated light/dark mode with smooth transitions
2. **Responsive Design**: Mobile-first approach with optimized desktop layouts
3. **Component Consistency**: Reusable components with clear specifications
4. **Accessibility First**: WCAG AA compliance throughout
5. **Performance Optimized**: Fast loading and smooth interactions
6. **Future-Ready**: Scalable architecture for evolving needs

The design balances 2026 aesthetic trends with timeless usability principles, ensuring the platform remains modern and functional for years to come.