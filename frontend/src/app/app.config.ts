import {provideHttpClient, withFetch, withInterceptors} from '@angular/common/http';
import {
  type ApplicationConfig,
  isDevMode,
  provideBrowserGlobalErrorListeners,
  provideZonelessChangeDetection,
} from '@angular/core';
import {provideRouter, UrlSerializer, withComponentInputBinding} from '@angular/router';
import {provideLifekitServiceWorker} from '@lifekit-hq/core/pwa';
import {provideAccountAppearance, provideGatewayAccount, provideWhatsNew} from '@lifekit-hq/ui';

import {accessTokenInterceptor, AccessTokenUrlSerializer} from './api/access-token';
import {APP_ROUTES} from './app.routes';
import {DEMO, DEMO_INTERCEPTORS} from './demo/demo';
import {VERSION} from './version';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideZonelessChangeDetection(),
    provideRouter(APP_ROUTES, withComponentInputBinding()),
    {provide: UrlSerializer, useClass: AccessTokenUrlSerializer},
    provideHttpClient(
      withFetch(),
      withInterceptors([accessTokenInterceptor, ...DEMO_INTERCEPTORS])
    ),
    // Appearance (mode, seed colour) follows the account: applied from the device cache at once,
    // written through to /api/me/preferences, and a failed save toasts. The account's preferences
    // load at start (the gate only serves the console to a signed-in user), so the server's
    // appearance wins over the device cache; a failed load leaves the cache in charge. The design
    // presets (Lifekit by default, Carbon, Linear) come with it.
    provideAccountAppearance(),
    // The signed-in user comes from the sign-in gate in front of the console (oauth2-proxy), which
    // answers /oauth2/userinfo on this same origin. Sign out ends the gate's session and lands back
    // on the console, which signs in again.
    provideGatewayAccount({
      userinfoUrl: '/oauth2/userinfo',
      signOutUrl: origin => `/oauth2/sign_out?rd=${encodeURIComponent(`${origin}/`)}`,
    }),
    // The console's own release notes (src/whats-new/notes.md, built into whats-new.json).
    provideWhatsNew({
      version: VERSION,
      // Relative, so it resolves under the console's /console/ base like the rest of the bundle.
      url: 'whats-new.json',
      storageKey: 'devclaw.whatsNew.lastSeen',
    }),
    // Precache-only: ngsw-config.json lists the bundle and /console/ navigations, never a feed.
    // `ng serve` has no ngsw, so the worker registers only in the production build (after the
    // app is stable, with the worker script revalidated). The hosted demo ships no worker.
    provideLifekitServiceWorker({enabled: !isDevMode() && !DEMO}),
  ],
};
