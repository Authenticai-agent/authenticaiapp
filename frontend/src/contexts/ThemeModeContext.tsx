import React, { createContext, useContext, useEffect, useState } from 'react';

export type ThemeMode = 'night' | 'day';

interface ThemeModeValue {
  mode: ThemeMode;
  setMode: (mode: ThemeMode) => void;
  toggle: () => void;
}

const STORAGE_KEY = 'authenticai-theme-mode';

const readStoredMode = (): ThemeMode => {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'day' ? 'day' : 'night';
  } catch {
    return 'night';
  }
};

const ThemeModeContext = createContext<ThemeModeValue>({
  mode: 'night',
  setMode: () => {},
  toggle: () => {},
});

/**
 * Evergreen comes in night (dark forest, the default) and day (light paper).
 * The classes go on <html> so menus, dropdowns and portals follow the mode too.
 */
export const ThemeModeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mode, setMode] = useState<ThemeMode>(readStoredMode);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.add('theme-evergreen');
    root.classList.toggle('eg-night', mode === 'night');
    root.classList.toggle('eg-day', mode === 'day');
    root.style.colorScheme = mode === 'night' ? 'dark' : 'light';
    try {
      localStorage.setItem(STORAGE_KEY, mode);
    } catch {
      /* private browsing: the choice just won't persist */
    }
  }, [mode]);

  const value: ThemeModeValue = {
    mode,
    setMode,
    toggle: () => setMode((m) => (m === 'night' ? 'day' : 'night')),
  };

  return <ThemeModeContext.Provider value={value}>{children}</ThemeModeContext.Provider>;
};

export const useThemeMode = () => useContext(ThemeModeContext);
