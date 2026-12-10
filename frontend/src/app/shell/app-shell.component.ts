import {
  ChangeDetectionStrategy,
  Component,
  computed,
  CUSTOM_ELEMENTS_SCHEMA,
  inject,
} from '@angular/core';
import {Router, RouterOutlet} from '@angular/router';
import {AppUpdateService} from '@lifekit-hq/core/pwa';
import {
  ACCOUNT_SIGN_OUT_ID,
  APPEARANCE_PALETTE_ITEMS,
  AppLayoutComponent,
  CmnPullRefreshService,
  CmnShellService,
  CmnWhatsNewService,
  type CommandPaletteItem,
  GATEWAY_ACCOUNT,
  layoutAccountFor,
  type MenuItem,
  type NavItem,
  WHATS_NEW_MENU_ID,
  whatsNewMenuItem,
} from '@lifekit-hq/ui';

import {GoalsFeed} from '../api/feeds';

/** The console's four pages: the phone's tabs and the sidebar's entries. */
export const NAV_ITEMS: NavItem[] = [
  {label: 'Needs you', icon: 'CircleAlert', route: '/needs-you'},
  {label: 'Goals', icon: 'Target', route: '/goals'},
  {label: 'Projects', icon: 'FolderGit2', route: '/projects'},
  {label: 'Verdicts', icon: 'Scale', route: '/verdicts'},
];

/** The phone's More tab: the account surface, which replaces the top bar's avatar there. */
export const MORE_ROUTE = '/more';

/** The account menu's Settings entry. */
export const SETTINGS_ROUTE = '/settings';

const PAGE_ITEMS: CommandPaletteItem[] = [
  ...NAV_ITEMS.map((item): CommandPaletteItem => ({
    id: item.route,
    label: item.label,
    icon: item.icon as string,
    group: 'Pages',
  })),
  {id: SETTINGS_ROUTE, label: 'Settings', icon: 'Settings', group: 'Pages'},
];
// Pull to refresh is a touch gesture; this is the reload a keyboard or a screen reader reaches.
// The layout treats a palette id without the leading underscore as a route to navigate to.
const REFRESH_ACTION_ID = '_refresh';
const REFRESH_PALETTE_ITEM: CommandPaletteItem = {
  id: REFRESH_ACTION_ID,
  label: 'Refresh this page',
  icon: 'RefreshCw',
  group: 'Actions',
};
const SIGN_OUT_PALETTE_ITEM: CommandPaletteItem = {
  id: ACCOUNT_SIGN_OUT_ID,
  label: 'Sign out',
  icon: 'LogOut',
  group: 'Actions',
};

/**
 * The console's frame: the shared layout owns the nav, palette, appearance and account menu. On a
 * phone the account lives on the More tab; Settings is the account menu's, never a tab.
 */
@Component({
  selector: 'dc-app-shell',
  imports: [AppLayoutComponent, RouterOutlet],
  changeDetection: ChangeDetectionStrategy.OnPush,
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
  template: `
    <cmn-app-layout
      [navItems]="navItems"
      [paletteItems]="paletteItems()"
      [account]="layoutAccount()"
      [tabRoutes]="tabRoutes"
      [moreRoute]="moreRoute"
      [versionLabel]="whatsNew.versionLabel"
      [versionDot]="whatsNew.hasUnread()"
      [phoneOverlay]="true"
      (navClick)="navigate($event)"
      (paletteAction)="onPaletteAction($event)"
      (versionClick)="whatsNew.open()"
      (avatarMenuSelect)="onAccountItem($event)"
      (signOut)="gateway.signOut()"
      brand="devclaw"
    >
      <lk-offline-banner cmnAppLayoutNotice />
      <lk-update-prompt
        [ready]="update.updateReady()"
        (lk-update-prompt-reload)="update.reload()"
        cmnAppLayoutNotice
      />
      <lk-install-hint cmnAppLayoutNotice />
      <router-outlet />
    </cmn-app-layout>
  `,
})
export class AppShellComponent {
  private readonly router = inject(Router);
  private readonly shell = inject(CmnShellService);
  private readonly pullRefresh = inject(CmnPullRefreshService);
  private readonly goals = inject(GoalsFeed);

  protected readonly gateway = inject(GATEWAY_ACCOUNT);
  protected readonly whatsNew = inject(CmnWhatsNewService);

  protected readonly update = inject(AppUpdateService);

  /** The gate's user as the layout takes it: identity, Settings, What's new and Sign out. */
  protected readonly layoutAccount = computed(() =>
    layoutAccountFor(this.gateway.user(), SETTINGS_ROUTE, [
      whatsNewMenuItem(this.whatsNew.hasUnread()),
    ])
  );
  protected readonly tabRoutes = NAV_ITEMS.map(item => item.route);
  protected readonly moreRoute = MORE_ROUTE;
  /** Needs you carries the number of goals waiting on the owner. */
  protected readonly navItems = NAV_ITEMS.map((item): NavItem =>
    item.route === '/needs-you' ? {...item, badge: () => this.goals.waiting()} : item
  );
  /** Sign out is offered in the palette only for a signed-in account. */
  protected readonly paletteItems = computed((): CommandPaletteItem[] => [
    ...PAGE_ITEMS,
    ...(this.pullRefresh.available() ? [REFRESH_PALETTE_ITEM] : []),
    ...APPEARANCE_PALETTE_ITEMS,
    ...(this.gateway.user() ? [SIGN_OUT_PALETTE_ITEM] : []),
  ]);

  // On the phone tab bar the shell does the navigating (last screen, scroll, pop to root on a
  // re-tap); navigating here too would fight it. The sidebar leaves navigation to the app.
  protected navigate(item: NavItem): void {
    if (this.shell.isPhone()) {
      return;
    }
    void this.router.navigateByUrl(item.route);
  }

  // The layout navigates to a page entry, applies the appearance entries and reports Sign out
  // through (signOut) itself.
  protected onPaletteAction(id: string): void {
    if (id === REFRESH_ACTION_ID) {
      void this.pullRefresh.refresh();
    }
  }

  // The layout navigates to Settings and reports Sign out itself; What's new is the app's.
  protected onAccountItem(item: MenuItem): void {
    if (item.id === WHATS_NEW_MENU_ID) {
      this.whatsNew.open();
    }
  }
}
