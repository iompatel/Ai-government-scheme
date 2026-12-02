import { useEffect, useState } from 'react';
import { User } from '../types';
import { getStoredUser, AUTH_EVENT, fetchCurrentUser } from '../services/api';

/**
 * Returns the signed-in user (or null) and keeps it in sync across every
 * mounted component when a sign-in, sign-out or registration happens.
 */
export function useAuth(): User | null {
  return useAuthState().user;
}

/**
 * Same as useAuth but also reports whether the stored session has been read.
 * Pages that redirect signed-out visitors must wait for `ready` first,
 * otherwise a signed-in user is bounced to /login on first render.
 */
export function useAuthState(): { user: User | null; ready: boolean } {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const sync = () => setUser(getStoredUser());
    sync();
    setReady(true);
    window.addEventListener(AUTH_EVENT, sync);
    return () => window.removeEventListener(AUTH_EVENT, sync);
  }, []);

  return { user, ready };
}

/** Validates the stored token against the server once; clears it if stale. */
export function useAuthVerified(): User | null {
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    let active = true;
    fetchCurrentUser().then((fresh) => {
      if (active) setUser(fresh);
    });
    const sync = () => setUser(getStoredUser());
    window.addEventListener(AUTH_EVENT, sync);
    return () => {
      active = false;
      window.removeEventListener(AUTH_EVENT, sync);
    };
  }, []);

  return user;
}
