import React from 'react';
import { useThemeMode } from '../contexts/ThemeModeContext';

/** Switches between night (dark) and day (light). Lives in the dark navbar and footer. */
const ThemeToggle: React.FC<{ className?: string; showLabel?: boolean }> = ({ className = '', showLabel = true }) => {
  const { mode, toggle } = useThemeMode();
  const next = mode === 'night' ? 'day' : 'night';
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={`Switch to ${next} mode`}
      title={`Switch to ${next} mode`}
      className={`inline-flex items-center gap-2 border border-bone/40 px-3 text-bone transition-colors hover:border-sand hover:text-sand focus:outline-none focus-visible:ring-2 focus-visible:ring-sand ${className}`}
    >
      {mode === 'night' ? (
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.4">
          <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />
        </svg>
      ) : (
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.4">
          <circle cx="12" cy="12" r="4.5" />
          <path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" />
        </svg>
      )}
      {showLabel && <span className="eg-label">{mode === 'night' ? 'Night' : 'Day'}</span>}
    </button>
  );
};

export default ThemeToggle;
