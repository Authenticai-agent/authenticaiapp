import React, { Suspense, lazy } from 'react';
import {
  Routes,
  Route,
  Navigate,
  useLocation,
  unstable_HistoryRouter as HistoryRouter,
  type HistoryRouterProps
} from 'react-router-dom';
import { createBrowserHistory } from 'history';
import { Toaster } from 'react-hot-toast';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { LocationProvider } from './contexts/LocationContext';
import { ThemeModeProvider } from './contexts/ThemeModeContext';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import LoadingSpinner from './components/LoadingSpinner';
import CookieConsent from './components/CookieConsent';

// Lazy load components for better performance
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const ProfileWellness = lazy(() => import('./pages/ProfileWellness'));
const AirQuality = lazy(() => import('./pages/AirQuality'));
const HazardMap = lazy(() => import('./pages/HazardMap'));
const Predictions = lazy(() => import('./pages/Predictions'));
const PremiumDashboard = lazy(() => import('./pages/PremiumDashboard'));
const SmartHome = lazy(() => import('./pages/SmartHome'));
const Subscription = lazy(() => import('./pages/Subscription'));
const GamificationDashboard = lazy(() => import('./pages/GamificationDashboard'));
const HealthTracking = lazy(() => import('./pages/HealthTracking'));
const PrivacyDashboard = lazy(() => import('./pages/PrivacyDashboard'));
const Coaching = lazy(() => import('./pages/Coaching'));
const FAQ = lazy(() => import('./pages/FAQ'));
const ManageDonation = lazy(() => import('./pages/ManageDonation'));
const TermsOfService = lazy(() => import('./pages/TermsOfService'));
const PrivacyPolicy = lazy(() => import('./pages/PrivacyPolicy'));
const CookiePolicy = lazy(() => import('./pages/CookiePolicy'));
const RefundPolicy = lazy(() => import('./pages/RefundPolicy'));
const HIPAANotice = lazy(() => import('./pages/HIPAANotice'));
const AcceptableUsePolicy = lazy(() => import('./pages/AcceptableUsePolicy'));
const SecurityPolicy = lazy(() => import('./pages/SecurityPolicy'));
const AccessibilityStatement = lazy(() => import('./pages/AccessibilityStatement'));
const APIMonitoring = lazy(() => import('./pages/APIMonitoring'));
const AirDetective = lazy(() => import('./pages/AirDetective'));
const Wellness = lazy(() => import('./pages/Wellness'));
const Feedback = lazy(() => import('./pages/Feedback'));
const AdminDashboard = lazy(() => import('./pages/AdminDashboard'));
const PollutionDefense = lazy(() => import('./pages/PollutionDefense'));
const PremiumFeatures = lazy(() => import('./pages/PremiumFeatures'));
const CalendarCallback = lazy(() => import('./pages/CalendarCallback'));
const BreathingLibrary = lazy(() => import('./pages/BreathingLibrary'));

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  // Add cache control headers to prevent back button access after logout
  React.useEffect(() => {
    // Prevent caching of protected pages
    window.history.pushState(null, '', window.location.href);
    
    const handlePopState = () => {
      window.history.pushState(null, '', window.location.href);
    };
    
    window.addEventListener('popstate', handlePopState);
    
    return () => {
      window.removeEventListener('popstate', handlePopState);
    };
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <LoadingSpinner size="lg" />
          <p className="mt-4 text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <Suspense fallback={<LoadingSpinner fullScreen={true} />}>{children}</Suspense>;
}

function PublicRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <LoadingSpinner size="lg" />
          <p className="mt-4 text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  return <Suspense fallback={<LoadingSpinner fullScreen={true} />}>{children}</Suspense>;
}

function PremiumRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <LoadingSpinner size="lg" />
          <p className="mt-4 text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // Check if user has premium subscription
  const isPremium = user.subscription_tier === 'premium' || user.subscription_tier === 'enterprise';

  if (!isPremium) {
    // Redirect to subscription page with message
    return <Navigate to="/subscription" state={{ message: 'This feature requires a premium subscription' }} replace />;
  }

  return <Suspense fallback={<LoadingSpinner fullScreen={true} />}>{children}</Suspense>;
}

// Define route configuration
const routes = [
  { 
    path: '/', 
    element: <ProtectedRoute><Navigate to="/dashboard" replace /></ProtectedRoute> 
  },
  {
    path: '/login',
    element: <PublicRoute><Login /></PublicRoute>
  },
  {
    path: '/register',
    element: <PublicRoute><Register /></PublicRoute>
  },
  {
    path: '/dashboard',
    element: <ProtectedRoute><Dashboard /></ProtectedRoute>
  },
  {
    path: '/profile',
    element: <ProtectedRoute><ProfileWellness /></ProtectedRoute>
  },
  {
    path: '/air-quality',
    element: <ProtectedRoute><AirQuality /></ProtectedRoute>
  },
  {
    path: '/map',
    element: <ProtectedRoute><HazardMap /></ProtectedRoute>
  },
  {
    path: '/predictions',
    element: <ProtectedRoute><Predictions /></ProtectedRoute>
  },
  {
    path: '/premium',
    element: <PremiumRoute><PremiumDashboard /></PremiumRoute>
  },
  {
    path: '/smart-home',
    element: <PremiumRoute><SmartHome /></PremiumRoute>
  },
  {
    path: '/subscription',
    element: <ProtectedRoute><Subscription /></ProtectedRoute>
  },
  {
    path: '/gamification',
    element: <ProtectedRoute><GamificationDashboard /></ProtectedRoute>
  },
  {
    path: '/health-tracking',
    element: <ProtectedRoute><HealthTracking /></ProtectedRoute>
  },
  {
    path: '/privacy',
    element: <ProtectedRoute><PrivacyDashboard /></ProtectedRoute>
  },
  {
    path: '/coaching',
    element: <ProtectedRoute><Coaching /></ProtectedRoute>
  },
  {
    path: '/wellness',
    element: <ProtectedRoute><Wellness /></ProtectedRoute>
  },
  {
    path: '/pollution-defense',
    element: <ProtectedRoute><PollutionDefense /></ProtectedRoute>
  },
  {
    path: '/premium-features',
    element: <ProtectedRoute><PremiumFeatures /></ProtectedRoute>
  },
  {
    path: '/admin',
    element: <ProtectedRoute><AdminDashboard /></ProtectedRoute>
  },
  {
    path: '/faq',
    element: <ProtectedRoute><FAQ /></ProtectedRoute>
  },
  {
    path: '/manage-donation',
    element: <ProtectedRoute><ManageDonation /></ProtectedRoute>
  },
  // Public policy pages
  {
    path: '/terms',
    element: <TermsOfService />
  },
  {
    path: '/privacy-policy',
    element: <PrivacyPolicy />
  },
  {
    path: '/cookie-policy',
    element: <CookiePolicy />
  },
  {
    path: '/refund-policy',
    element: <RefundPolicy />
  },
  {
    path: '/hipaa-notice',
    element: <HIPAANotice />
  },
  {
    path: '/acceptable-use',
    element: <AcceptableUsePolicy />
  },
  {
    path: '/security-policy',
    element: <SecurityPolicy />
  },
  {
    path: '/accessibility',
    element: <AccessibilityStatement />
  },
  {
    path: '/api-monitoring',
    element: <ProtectedRoute><APIMonitoring /></ProtectedRoute>
  },
  {
    path: '/air-detective',
    element: <ProtectedRoute><AirDetective /></ProtectedRoute>
  },
  {
    path: '/feedback',
    element: <Feedback />
  },
  {
    path: '/calendar-callback',
    element: <CalendarCallback />
  },
  {
    path: '/breathing',
    element: <ProtectedRoute><BreathingLibrary /></ProtectedRoute>
  },
  // Add a catch-all route for 404s
  { 
    path: '*', 
    element: <ProtectedRoute><Navigate to="/dashboard" replace /></ProtectedRoute> 
  }
];

function AppContent() {
  const { user } = useAuth();
  const location = useLocation();

  return (
    <div className="min-h-screen flex flex-col">
      {user && <Navbar />}
      <main className={`flex-grow ${user ? 'pt-16' : ''}`}>
        <Routes location={location} key={location.pathname}>
          {routes.map((route, index) => (
            <Route key={`${route.path}-${index}`} path={route.path} element={route.element} />
          ))}
        </Routes>
      </main>
      
      <Footer />
      
      {/* Onboarding overlay - TEMPORARILY DISABLED */}
      {/* <OnboardingOverlay
        isVisible={showOnboarding}
        onComplete={handleOnboardingComplete}
        onSkip={handleOnboardingSkip}
      /> */}
      
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: '#363636',
            color: '#fff',
          },
          success: {
            duration: 3000,
            iconTheme: {
              primary: '#22c55e',
              secondary: '#fff',
            },
          },
          error: {
            duration: 5000,
            iconTheme: {
              primary: '#ef4444',
              secondary: '#fff',
            },
          },
        }}
      />
    </div>
  );
}

// Create a custom history object with proper typing
const history = createBrowserHistory() as unknown as HistoryRouterProps['history'];

function App() {
  return (
    <React.StrictMode>
      <ThemeModeProvider>
      <AuthProvider>
        <LocationProvider>
          <HistoryRouter
            history={history}
            future={{
              v7_startTransition: true,
              v7_relativeSplatPath: true
            }}
          >
            <Suspense fallback={
              <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                  <LoadingSpinner size="lg" />
                  <p className="mt-4 text-gray-600">Loading application...</p>
                </div>
              </div>
            }>
              <AppContent />
              {/* Temporarily disabled feedback button to fix navigation */}
              {/* <FeedbackButton /> */}
            </Suspense>
            <CookieConsent />
          </HistoryRouter>
        </LocationProvider>
      </AuthProvider>
      </ThemeModeProvider>
    </React.StrictMode>
  );
}

export default App;
