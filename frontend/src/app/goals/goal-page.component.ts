import {JsonPipe} from '@angular/common';
import {ChangeDetectionStrategy, Component, computed, inject, input, signal} from '@angular/core';
import {RouterLink} from '@angular/router';
import {
  AlertComponent,
  AsyncStateComponent,
  EmptyStateComponent,
  ListItemRowComponent,
  PageComponent,
  StatusIndicatorComponent,
  TagComponent,
} from '@lifekit-hq/ui';

import {type SessionRow, type VerdictRow} from '../api/devclaw.model';
import {DevclawApiService, errorText} from '../api/devclaw-api.service';
import {POLL_MS} from '../api/feeds';
import {feedStatus, liveFeed} from '../api/live-feed';
import {AttentionCardComponent} from '../components/attention-card.component';
import {DecideFormComponent} from '../components/decide-form.component';
import {VerdictListComponent} from '../components/verdict-list.component';
import {SectionComponent} from '../shared/section.component';
import {exitVariant, stateIsLive, stateVariant} from '../shared/status';
import {ago, AgoPipe} from '../shared/time';
import {UsageComponent} from '../shared/usage';
import {noVerdictMessage} from './goal-closed';
import {GoalGraphComponent} from './goal-graph.component';
import {GoalVerbs} from './goal-verbs.service';
import {PlanSectionComponent} from './plan-section.component';

const SHORT_ID = 8;

export function issueUrl(repoUrl: string, issue: number): string {
  return `${repoUrl.replace(/\.git$/, '')}/issues/${issue}`;
}

/**
 * The goal's PR: the newest verdict that carries a `prUrl`, else the GitHub pull-request
 * search for the goal's branch (`head:goal/<id>`).
 */
export function goalPrUrl(
  repoUrl: string,
  goalId: string,
  verdicts: readonly Pick<VerdictRow, 'createdAt' | 'prUrl'>[],
  lastSessionPrUrl?: string | null
): string {
  const newest = verdicts
    .filter(v => v.prUrl)
    .reduce<Pick<VerdictRow, 'createdAt' | 'prUrl'> | null>(
      (best, v) => (!best || v.createdAt > best.createdAt ? v : best),
      null
    );
  const direct = newest?.prUrl || lastSessionPrUrl;
  if (direct) {
    return direct;
  }
  const query = encodeURIComponent(`is:pr head:goal/${goalId}`);
  return `${repoUrl.replace(/\.git$/, '')}/pulls?q=${query}`;
}

/** One goal: its contract, what it needs, its sessions, verdicts and decisions. */
@Component({
  selector: 'dc-goal-page',
  imports: [
    AgoPipe,
    AlertComponent,
    AsyncStateComponent,
    AttentionCardComponent,
    DecideFormComponent,
    EmptyStateComponent,
    GoalGraphComponent,
    JsonPipe,
    ListItemRowComponent,
    PageComponent,
    PlanSectionComponent,
    RouterLink,
    SectionComponent,
    StatusIndicatorComponent,
    TagComponent,
    UsageComponent,
    VerdictListComponent,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <cmn-page kind="detail">
      @if (feed.state().data && error(); as message) {
        <cmn-alert variant="error">{{ message }}</cmn-alert>
      }
      <cmn-async-state
        [status]="feedStatus(feed.state())"
        [errorMessage]="error() ?? ''"
        (retry)="feed.reload()"
        skeletonShape="detail"
        emptySubMessage="This goal has nothing to show yet."
        class="block"
        retryable
      >
        <div class="flex flex-col gap-cmn-section-gap">
          @if (goal(); as g) {
            <header class="flex flex-wrap items-start justify-between gap-cmn-4">
              <div class="flex min-w-0 flex-1 basis-64 flex-col gap-cmn-1">
                @if (g.objective) {
                  <p class="break-words text-cmn-md font-medium text-text-primary">
                    {{ g.objective }}
                  </p>
                }
                <p class="font-mono text-cmn-xs text-text-secondary">
                  <a
                    [routerLink]="['/projects', g.projectId]"
                    class="cmn-link cmn-link--underlined"
                    >{{ g.projectId }}</a
                  >
                  · <code>{{ g.branch }}</code>
                </p>
                <dc-usage [usage]="g.usage" />
              </div>
              <cmn-status-indicator
                [variant]="stateVariant(g.outcome ?? g.state)"
                [live]="stateIsLive(g.state)"
              >
                {{ g.outcome ?? g.state }}
              </cmn-status-indicator>
            </header>

            <dc-section heading="The contract">
              <p class="flex flex-wrap gap-cmn-3 text-cmn-sm">
                @for (n of g.issues; track n) {
                  <a
                    [href]="issueUrl(g.repoUrl, n)"
                    class="cmn-link"
                    target="_blank"
                    rel="noopener noreferrer"
                    >issue #{{ n }}</a
                  >
                }
                <a
                  [href]="goalPrUrl(g.repoUrl, g.id, g.verdicts, g.lastSession?.prUrl)"
                  class="cmn-link"
                  target="_blank"
                  rel="noopener noreferrer"
                  >the PR</a
                >
              </p>
            </dc-section>

            @if (g.parentIssue) {
              <dc-section heading="Task graph">
                <dc-goal-graph [goalId]="g.id" />
              </dc-section>
            }
            <dc-plan-section [goalId]="g.id" />

            @if (g.attention; as attention) {
              <dc-section heading="Needs you">
                <dc-attention-card
                  [goalId]="g.id"
                  [attention]="attention"
                  [cancellable]="true"
                  (decided)="feed.reload()"
                  (cancelRequested)="cancel()"
                />
              </dc-section>
            } @else if (!g.outcome) {
              <dc-section heading="Decide">
                <p class="text-cmn-sm text-text-secondary">
                  Posted on the issue as an instruction mentioning the bot; it is read on the next
                  check. This is the owner's one verb.
                </p>
                <dc-decide-form
                  [goalId]="g.id"
                  [cancellable]="true"
                  (decided)="feed.reload()"
                  (cancelRequested)="cancel()"
                  placeholder="e.g. use SQLite; or: accept the gate's finding as a follow-up and close"
                />
              </dc-section>
            }

            <dc-section [count]="g.sessions.length" [flush]="true" heading="Sessions">
              @for (s of g.sessions; track s.id) {
                <cmn-list-item-row [label]="s.exitDetail || '—'" [sublabel]="sublabel(s)">
                  <span meta class="flex items-center gap-cmn-2">
                    <cmn-tag [variant]="exitVariant(s.exit ?? s.status)">{{
                      s.exit ?? s.status
                    }}</cmn-tag>
                    <dc-usage [usage]="s.usage" [compact]="true" class="hidden sm:inline" />
                  </span>
                  <a
                    [routerLink]="['/sessions', s.id]"
                    actions
                    class="cmn-link cmn-hit-slop font-mono text-cmn-xs"
                    >{{ s.id.slice(0, shortId) }} →</a
                  >
                </cmn-list-item-row>
              } @empty {
                <cmn-empty-state
                  variant="bare"
                  message="No session yet"
                  subMessage="A session starts when the world moves."
                />
              }
            </dc-section>

            <dc-section [count]="g.verdicts.length" heading="Verdicts">
              @if (g.verdicts.length) {
                <dc-verdict-list [rows]="g.verdicts" />
              } @else {
                <p class="text-cmn-sm text-text-secondary">{{ noVerdict(g.outcome) }}</p>
              }
            </dc-section>

            <dc-section heading="Decisions">
              <ul class="divide-y divide-border-default text-cmn-sm">
                @for (d of g.decisions; track d.id) {
                  <li class="py-cmn-2 text-text-primary">
                    <span class="font-mono text-cmn-xs text-text-secondary">{{
                      d.madeAt | ago
                    }}</span>
                    — {{ d.text }}
                    @if (d.commentUrl) {
                      ·
                      <a
                        [href]="d.commentUrl"
                        class="cmn-link cmn-link--underlined"
                        target="_blank"
                        rel="noopener noreferrer"
                        >thread</a
                      >
                    }
                  </li>
                } @empty {
                  <li class="text-text-secondary">None.</li>
                }
              </ul>
            </dc-section>

            <dc-section heading="World the last session saw">
              <pre class="cmn-code-block cmn-code-block--bare">{{
                g.lastSeen ? (g.lastSeen | json) : '—'
              }}</pre>
            </dc-section>
          }
        </div>
      </cmn-async-state>
    </cmn-page>
  `,
})
export class GoalPageComponent {
  private readonly api = inject(DevclawApiService);
  private readonly verbs = inject(GoalVerbs);
  private readonly verbError = signal<string | null>(null);

  /** The route's `:id`. */
  public readonly id = input.required<string>();

  protected readonly feedStatus = feedStatus;
  protected readonly feed = liveFeed(id => this.api.goal(id), POLL_MS, this.id);
  protected readonly goal = computed(() => this.feed.state().data);
  protected readonly error = computed(() => this.verbError() ?? this.feed.state().error);
  protected readonly shortId = SHORT_ID;
  protected readonly issueUrl = issueUrl;
  protected readonly goalPrUrl = goalPrUrl;
  protected readonly stateVariant = stateVariant;
  protected readonly stateIsLive = stateIsLive;
  protected readonly exitVariant = exitVariant;
  protected readonly noVerdict = noVerdictMessage;

  protected sublabel(s: SessionRow): string {
    return `${ago(s.createdAt)} · ${s.kind === 'review_repository' ? 'review' : 'session'}`;
  }

  protected cancel(): void {
    this.verbError.set(null);
    this.verbs.cancel(this.id()).subscribe({
      next: cancelled => cancelled && this.feed.reload(),
      error: (e: unknown) => this.verbError.set(errorText(e)),
    });
  }
}
