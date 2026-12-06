import React, { Fragment } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Disclosure, Menu, Transition } from '@headlessui/react';
import { Bars3Icon, XMarkIcon, UserCircleIcon, ChevronDownIcon, LockClosedIcon } from '@heroicons/react/24/outline';
import { useAuth } from '../contexts/AuthContext';
import clsx from 'clsx';
import ThemeToggle from './ThemeToggle';

const activeNavigation = [
  { name: 'Dashboard', href: '/dashboard' },
  { name: 'Air Quality', href: '/air-quality' },
  { name: 'Map', href: '/map' },
  { name: 'Pollution Defense', href: '/pollution-defense' },
  { name: 'Privacy', href: '/privacy' },
  { name: 'FAQ', href: '/faq' },
  { name: 'Feedback', href: '/feedback' },
];

const wellnessMenu = [
  { name: 'Wellness Hub', href: '/wellness', icon: '🧘', description: 'Check-ins & self-care' },
  { name: 'Breathing Exercises', href: '/breathing', icon: '🫁', description: '45 breathing techniques' },
];

const games = [
  { name: 'AirDetective', href: '/air-detective', icon: '🔍', available: true, description: 'Spot hidden air pollutants' },
  { name: 'Water Quality Quest', href: '/games/water-quality-quest.html', icon: '🌊', available: true, description: '30-chapter environmental adventure' },
  { name: 'Energy Saver', href: '/energy-saver', icon: '⚡', available: false, description: 'Coming Soon' },
  { name: 'Waste Warrior', href: '/waste-warrior', icon: '♻️', available: false, description: 'Coming Soon' },
  { name: 'Climate Challenge', href: '/climate-challenge', icon: '🌍', available: false, description: 'Coming Soon' },
  { name: 'Eco Builder', href: '/eco-builder', icon: '🏗️', available: false, description: 'Coming Soon' },
  { name: 'Green Transport', href: '/green-transport', icon: '🚲', available: false, description: 'Coming Soon' },
];

const premiumFeatures = [
  { name: 'Premium Features', href: '/premium-features', icon: '✨' },
  { name: 'Predictions', href: '/predictions', icon: '🔮' },
  { name: 'Coaching', href: '/coaching', icon: '💪' },
  { name: 'Health Tracking', href: '/health-tracking', icon: '❤️' },
  { name: 'Journey', href: '/gamification', icon: '🎮' },
  { name: 'Smart Home', href: '/smart-home', icon: '🏠' },
];

const PRESET_AVATARS = [
  { id: 'avatar-1', emoji: '😊' },
  { id: 'avatar-2', emoji: '🌟' },
  { id: 'avatar-3', emoji: '🦋' },
  { id: 'avatar-4', emoji: '🌸' },
  { id: 'avatar-5', emoji: '💚' },
];

const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  
  // Force re-render when user changes
  const userKey = user?.id || 'no-user';

  const renderAvatar = (size: 'sm' | 'md' = 'sm') => {
    const sizeClasses = size === 'sm' ? 'h-8 w-8' : 'h-10 w-10';
    
    if (!user?.avatar) {
      return <UserCircleIcon className={`${sizeClasses} text-gray-400`} />;
    }

    // Check if it's a preset avatar
    const preset = PRESET_AVATARS.find(a => a.id === user.avatar);
    if (preset) {
      return (
        <div className={`${sizeClasses} rounded-full bg-gray-100 flex items-center justify-center text-2xl`}>
          {preset.emoji}
        </div>
      );
    }

    // It's an uploaded image
    if (user.avatar.startsWith('data:image')) {
      return (
        <img 
          src={user.avatar} 
          alt="Avatar" 
          className={`${sizeClasses} rounded-full object-cover`} 
        />
      );
    }

    return <UserCircleIcon className={`${sizeClasses} text-gray-400`} />;
  };

  return (
    <Disclosure as="nav" key={userKey} className="theme-evergreen eg-night bg-evergreen-950 border-b border-white/10 fixed w-full top-0 z-50">
      {({ open }) => (
        <>
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between h-16">
              <div className="flex">
                <div className="flex-shrink-0 flex items-center">
                  <Link to="/dashboard" className="flex items-center gap-3 text-bone font-label text-[13px] font-semibold tracking-[0.32em]">
                    <svg aria-hidden="true" width="20" height="28" viewBox="0 0 28 36" fill="none" stroke="currentColor" strokeWidth="1.4">
                      <path d="M14 2 V34 M14 8 L6 14 M14 8 L22 14 M14 15 L4 22 M14 15 L24 22 M14 22 L6 29 M14 22 L22 29" />
                    </svg>
                    AUTHENTICAI
                  </Link>
                </div>
                <div className="hidden lg:ml-8 lg:flex lg:space-x-6 lg:items-center">
                  {activeNavigation.map((item) => (
                    <Link
                      key={item.name}
                      to={item.href}
                      className={clsx(
                        'inline-flex items-center px-1 pt-1 border-b-2 font-label text-[11px] font-semibold uppercase tracking-[0.16em] transition-colors duration-200',
                        location.pathname === item.href
                          ? 'border-bone text-bone'
                          : 'border-transparent text-[#D9D4C7] hover:border-sand hover:text-bone'
                      )}
                    >
                      {item.name}
                    </Link>
                  ))}
                  
                  {/* Games Dropdown */}
                  <Menu as="div" className="relative">
                    <Menu.Button className={clsx(
                      'inline-flex items-center px-1 pt-1 border-b-2 font-label text-[11px] font-semibold uppercase tracking-[0.16em] transition-colors duration-200',
                      games.some(game => game.href === location.pathname)
                        ? 'border-bone text-bone'
                        : 'border-transparent text-[#D9D4C7] hover:border-sand hover:text-bone'
                    )}>
                      🎮 Games
                      <ChevronDownIcon className="ml-1 h-4 w-4" />
                    </Menu.Button>
                    <Transition
                      as={Fragment}
                      enter="transition ease-out duration-100"
                      enterFrom="transform opacity-0 scale-95"
                      enterTo="transform opacity-100 scale-100"
                      leave="transition ease-in duration-75"
                      leaveFrom="transform opacity-100 scale-100"
                      leaveTo="transform opacity-0 scale-95"
                    >
                      <Menu.Items className="absolute left-0 z-10 mt-2 w-64 origin-top-left rounded-md bg-white shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none">
                        <div className="py-1">
                          <div className="px-4 py-2 text-xs text-gray-500 font-semibold uppercase tracking-wide border-b">
                            Educational Games
                          </div>
                          {games.map((game) => (
                            <Menu.Item key={game.name} disabled={!game.available}>
                              {({ active }) => (
                                game.available ? (
                                  game.href.endsWith('.html') ? (
                                    <a
                                      href={game.href}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className={clsx(
                                        'px-4 py-2 text-sm flex items-center',
                                        active ? 'bg-gray-50 text-gray-900' : 'text-gray-700'
                                      )}
                                    >
                                      <span className="mr-2 text-lg">{game.icon}</span>
                                      <div className="flex-1">
                                        <div className="font-medium">{game.name}</div>
                                        <div className="text-xs text-gray-500">{game.description}</div>
                                      </div>
                                    </a>
                                  ) : (
                                    <Link
                                      to={game.href}
                                      className={clsx(
                                        'px-4 py-2 text-sm flex items-center',
                                        active ? 'bg-gray-50 text-gray-900' : 'text-gray-700'
                                      )}
                                    >
                                      <span className="mr-2 text-lg">{game.icon}</span>
                                      <div className="flex-1">
                                        <div className="font-medium">{game.name}</div>
                                        <div className="text-xs text-gray-500">{game.description}</div>
                                      </div>
                                    </Link>
                                  )
                                ) : (
                                  <div
                                    className={clsx(
                                      'px-4 py-2 text-sm text-gray-400 cursor-not-allowed flex items-center',
                                      active && 'bg-gray-50'
                                    )}
                                  >
                                    <span className="mr-2 text-lg">{game.icon}</span>
                                    <div className="flex-1">
                                      <div className="font-medium">{game.name}</div>
                                      <div className="text-xs">{game.description}</div>
                                    </div>
                                    <LockClosedIcon className="ml-auto h-4 w-4" />
                                  </div>
                                )
                              )}
                            </Menu.Item>
                          ))}
                        </div>
                      </Menu.Items>
                    </Transition>
                  </Menu>
                  
                  {/* Wellness Dropdown */}
                  <Menu as="div" className="relative">
                    <Menu.Button className="inline-flex items-center px-1 pt-1 border-b-2 border-transparent font-label text-[11px] font-semibold uppercase tracking-[0.16em] text-[#D9D4C7] hover:text-bone hover:border-sand">
                      Wellness
                      <ChevronDownIcon className="ml-1 h-4 w-4" />
                    </Menu.Button>
                    <Transition
                      as={Fragment}
                      enter="transition ease-out duration-100"
                      enterFrom="transform opacity-0 scale-95"
                      enterTo="transform opacity-100 scale-100"
                      leave="transition ease-in duration-75"
                      leaveFrom="transform opacity-100 scale-100"
                      leaveTo="transform opacity-0 scale-95"
                    >
                      <Menu.Items className="absolute left-0 z-10 mt-2 w-64 origin-top-left rounded-md bg-white shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none">
                        <div className="py-1">
                          <div className="px-4 py-2 text-xs text-gray-500 font-semibold uppercase tracking-wide border-b">
                            Wellness & Breathing
                          </div>
                          {wellnessMenu.map((item) => (
                            <Menu.Item key={item.name}>
                              {({ active }) => (
                                <Link
                                  to={item.href}
                                  className={clsx(
                                    'px-4 py-3 text-sm flex items-start',
                                    active ? 'bg-gray-50 text-gray-900' : 'text-gray-700'
                                  )}
                                >
                                  <span className="mr-3 text-lg">{item.icon}</span>
                                  <div>
                                    <div className="font-medium">{item.name}</div>
                                    <div className="text-xs text-gray-500">{item.description}</div>
                                  </div>
                                </Link>
                              )}
                            </Menu.Item>
                          ))}
                        </div>
                      </Menu.Items>
                    </Transition>
                  </Menu>
                  
                  {/* Premium Features Dropdown */}
                  <Menu as="div" className="relative">
                    <Menu.Button className="inline-flex items-center px-1 pt-1 border-b-2 border-transparent font-label text-[11px] font-semibold uppercase tracking-[0.16em] text-[#D9D4C7] hover:text-bone hover:border-sand">
                      Premium Features
                      <ChevronDownIcon className="ml-1 h-4 w-4" />
                    </Menu.Button>
                    <Transition
                      as={Fragment}
                      enter="transition ease-out duration-100"
                      enterFrom="transform opacity-0 scale-95"
                      enterTo="transform opacity-100 scale-100"
                      leave="transition ease-in duration-75"
                      leaveFrom="transform opacity-100 scale-100"
                      leaveTo="transform opacity-0 scale-95"
                    >
                      <Menu.Items className="absolute left-0 z-10 mt-2 w-56 origin-top-left rounded-md bg-white shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none">
                        <div className="py-1">
                          <div className="px-4 py-2 text-xs text-gray-500 font-semibold uppercase tracking-wide border-b">
                            Premium Features
                          </div>
                          {premiumFeatures.map((feature) => (
                            <Menu.Item key={feature.name}>
                              {({ active }) => (
                                <Link
                                  to={feature.href}
                                  className={clsx(
                                    'px-4 py-2 text-sm flex items-center',
                                    active ? 'bg-gray-50 text-gray-900' : 'text-gray-700'
                                  )}
                                >
                                  <span className="mr-2">{feature.icon}</span>
                                  {feature.name}
                                </Link>
                              )}
                            </Menu.Item>
                          ))}
                        </div>
                      </Menu.Items>
                    </Transition>
                  </Menu>
                </div>
              </div>
              <div className="hidden lg:ml-6 lg:flex lg:items-center">
                <ThemeToggle className="h-10" />
                <Menu as="div" className="ml-3 relative">
                  <div>
                    <Menu.Button className="bg-white flex text-sm rounded-full focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-evergreen-950 focus:ring-sand">
                      <span className="sr-only">Open user menu</span>
                      {renderAvatar('sm')}
                    </Menu.Button>
                  </div>
                  <Transition
                    as={Fragment}
                    enter="transition ease-out duration-200"
                    enterFrom="transform opacity-0 scale-95"
                    enterTo="transform opacity-100 scale-100"
                    leave="transition ease-in duration-75"
                    leaveFrom="transform opacity-100 scale-100"
                    leaveTo="transform opacity-0 scale-95"
                  >
                    <Menu.Items className="origin-top-right absolute right-0 mt-2 w-48 rounded-md shadow-lg py-1 bg-white ring-1 ring-black ring-opacity-5 focus:outline-none">
                      <Menu.Item>
                        {({ active }) => (
                          <Link
                            to="/profile"
                            className={clsx(
                              active ? 'bg-gray-100' : '',
                              'block px-4 py-2 text-sm text-gray-700'
                            )}
                          >
                            Profile
                          </Link>
                        )}
                      </Menu.Item>
                      <Menu.Item>
                        {({ active }) => (
                          <Link
                            to="/manage-donation"
                            className={clsx(
                              active ? 'bg-gray-100' : '',
                              'block px-4 py-2 text-sm text-gray-700'
                            )}
                          >
                            Donations
                          </Link>
                        )}
                      </Menu.Item>
                      <Menu.Item>
                        {({ active }) => (
                          <span
                            className={clsx(
                              'block px-4 py-2 text-sm text-gray-400 cursor-not-allowed'
                            )}
                            title="Coming soon"
                          >
                            Subscription
                          </span>
                        )}
                      </Menu.Item>
                      <Menu.Item>
                        {({ active }) => (
                          <Link
                            to="/privacy"
                            className={clsx(
                              active ? 'bg-gray-100' : '',
                              'block px-4 py-2 text-sm text-gray-700'
                            )}
                          >
                            Privacy & Data
                          </Link>
                        )}
                      </Menu.Item>
                      <Menu.Item>
                        {({ active }) => (
                          <button
                            onClick={logout}
                            className={clsx(
                              active ? 'bg-gray-100' : '',
                              'block w-full text-left px-4 py-2 text-sm text-gray-700'
                            )}
                          >
                            Sign out
                          </button>
                        )}
                      </Menu.Item>
                    </Menu.Items>
                  </Transition>
                </Menu>
              </div>
              <div className="-mr-2 flex items-center gap-2 lg:hidden">
                <ThemeToggle className="h-10" showLabel={false} />
                <Disclosure.Button className="bg-white inline-flex items-center justify-center p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-sand">
                  <span className="sr-only">Open main menu</span>
                  {open ? (
                    <XMarkIcon className="block h-6 w-6" aria-hidden="true" />
                  ) : (
                    <Bars3Icon className="block h-6 w-6" aria-hidden="true" />
                  )}
                </Disclosure.Button>
              </div>
            </div>
          </div>

          <Disclosure.Panel className="lg:hidden">
            <div className="pt-2 pb-3 space-y-1">
              {activeNavigation.map((item) => (
                <Disclosure.Button
                  key={item.name}
                  as={Link}
                  to={item.href}
                  className={clsx(
                    'block pl-3 pr-4 py-2 border-l-4 text-base font-medium transition-colors duration-200',
                    location.pathname === item.href
                      ? 'bg-white/5 border-sand text-bone'
                      : 'border-transparent text-gray-600 hover:bg-gray-50 hover:border-gray-300 hover:text-gray-800'
                  )}
                >
                  {item.name}
                </Disclosure.Button>
              ))}
              
              {/* Games Section - Mobile */}
              <div className="border-t border-gray-200 mt-2 pt-2">
                <div className="pl-3 pr-4 py-2 text-xs text-gray-500 font-semibold uppercase tracking-wide">
                  🎮 Educational Games
                </div>
                {games.map((game) => (
                  game.available ? (
                    game.href.endsWith('.html') ? (
                      <a
                        key={game.name}
                        href={game.href}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="block pl-3 pr-4 py-2 border-l-4 border-transparent text-base font-medium text-gray-600 hover:bg-gray-50 hover:border-gray-300 hover:text-gray-800 transition-colors duration-200"
                      >
                        <div className="flex items-center">
                          <span className="mr-2">{game.icon}</span>
                          <div className="flex-1">
                            <div>{game.name}</div>
                            <div className="text-xs text-gray-500">{game.description}</div>
                          </div>
                        </div>
                      </a>
                    ) : (
                      <Disclosure.Button
                        key={game.name}
                        as={Link}
                        to={game.href}
                        className={clsx(
                          'block pl-3 pr-4 py-2 border-l-4 text-base font-medium transition-colors duration-200',
                          location.pathname === game.href
                            ? 'bg-white/5 border-sand text-bone'
                            : 'border-transparent text-gray-600 hover:bg-gray-50 hover:border-gray-300 hover:text-gray-800'
                        )}
                      >
                        <div className="flex items-center">
                          <span className="mr-2">{game.icon}</span>
                          <div className="flex-1">
                            <div>{game.name}</div>
                            <div className="text-xs text-gray-500">{game.description}</div>
                          </div>
                        </div>
                      </Disclosure.Button>
                    )
                  ) : (
                    <div
                      key={game.name}
                      className="block pl-3 pr-4 py-2 border-l-4 border-transparent text-base font-medium text-gray-400 cursor-not-allowed"
                    >
                      <div className="flex items-center">
                        <span className="mr-2">{game.icon}</span>
                        <div className="flex-1">
                          <div>{game.name}</div>
                          <div className="text-xs">{game.description}</div>
                        </div>
                        <LockClosedIcon className="h-4 w-4" />
                      </div>
                    </div>
                  )
                ))}
              </div>
              
              <div className="border-t border-gray-200 mt-2 pt-2">
                <div className="pl-3 pr-4 py-2 text-xs text-gray-500 font-semibold uppercase tracking-wide">
                  Premium Features (Coming Soon)
                </div>
                {premiumFeatures.map((feature) => (
                  <div
                    key={feature.name}
                    className="block pl-3 pr-4 py-2 border-l-4 border-transparent text-base font-medium text-gray-400 cursor-not-allowed flex items-center"
                  >
                    <span className="mr-2">{feature.icon}</span>
                    {feature.name}
                    <LockClosedIcon className="ml-auto h-4 w-4" />
                  </div>
                ))}
              </div>
            </div>
            <div className="pt-4 pb-3 border-t border-gray-200">
              <div className="flex items-center px-4">
                <div className="flex-shrink-0">
                  {renderAvatar('md')}
                </div>
                <div className="ml-3">
                  <div className="text-base font-medium text-gray-800">
                    {user?.first_name} {user?.last_name}
                  </div>
                  <div className="text-sm font-medium text-gray-500">{user?.email}</div>
                </div>
              </div>
              <div className="mt-3 space-y-1">
                <Disclosure.Button
                  as={Link}
                  to="/profile"
                  className="block px-4 py-2 text-base font-medium text-gray-500 hover:text-gray-800 hover:bg-gray-100"
                >
                  Profile
                </Disclosure.Button>
                <Disclosure.Button
                  as={Link}
                  to="/manage-donation"
                  className="block px-4 py-2 text-base font-medium text-gray-500 hover:text-gray-800 hover:bg-gray-100"
                >
                  Donations
                </Disclosure.Button>
                <span
                  className="block px-4 py-2 text-base font-medium text-gray-400 cursor-not-allowed"
                  title="Coming soon"
                >
                  Subscription
                </span>
                <Disclosure.Button
                  as="button"
                  onClick={logout}
                  className="block w-full text-left px-4 py-2 text-base font-medium text-gray-500 hover:text-gray-800 hover:bg-gray-100"
                >
                  Sign out
                </Disclosure.Button>
              </div>
            </div>
          </Disclosure.Panel>
        </>
      )}
    </Disclosure>
  );
};

export default Navbar;
