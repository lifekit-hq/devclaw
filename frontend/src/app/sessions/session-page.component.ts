import {JsonPipe} from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
  input,
  signal,
  untracked,
} from '@angular/core';
import {RouterLink} from '@angular/router';
import {
  AlertComponent,
  AsyncStateComponent,
  ButtonComponent,
  CheckboxComponent,
  PageComponent,
  TagComponent,
} from '@lifekit-hq/ui';
import {finalize, type Subscription} from 'rxjs';

import {type TaskEvent, type TaskRow} from '../api/devclaw.model';
import {DevclawApiService, errorText} from '../api/devclaw-api.service';
import {POLL_MS} from '../api/feeds';
import {feedStatus, liveFeed} from '../api/live-feed';
import {SectionComponent} from '../shared/section.component';
import {exitVariant} from '../shared/status';
import {ago, utcSecond} from '../shared/time';
import {UsageComponent} from '../shared/usage';

const NOT_FOUND = 404;
const SUMMARY_TEXT = 120;
const SHORT_SHA = 7;
/** Events fetched per request. */
export const EVENT_PAGE = 100;
const FACT_VALUE = 120;
/** A session in either state still changes; any other status is its final record. */
const LIVE_STATUSES = new Set(['pending', 'queued', 'running']);
const INDENT = 2;
/** Parts of the record shown as short `key: value` lists instead of JSON. */
const FACT_PARTS = new Set(['Verify', 'Delivery']);

/** One `key: value` fact of a recorded object; nested values are cut to one short line. */
export interface Fact {
  key: string;
  value: string;
}

/** A recorded object as short facts — never the whole JSON. */
export function factList(value: unknown): Fact[] {
  if (!value || typeof value !== 'object') {
    return [];
  }
  return Object.entries(value).map(([key, v]) => {
    const text = typeof v === 'string' ? v : (JSON.stringify(v) ?? String(v));
    return {key, value: text.length > FACT_VALUE ? `${text.slice(0, FACT_VALUE)}…` : text};
  });
}

/** An event's payload, indented for the disclosure; text that is not JSON stays as written. */
export function prettyPayload(payloadJson: string): string {
  try {
    return JSON.stringify(JSON.parse(payloadJson), null, INDENT);
  } catch {
    return payloadJson;
  }
}

/** One `name: value` row of the record; a row with `at` is a time and can show its exact form. */
interface RecordRow {
  name: string;
  value: string;
  at?: number | null;
  title?: string;
}

function oneLine(text: string): string {
  const flat = text.replace(/\s+/g, ' ').trim();
  return flat.length > SUMMARY_TEXT ? `${flat.slice(0, SUMMARY_TEXT)}…` : flat;
}

/** One readable phrase for an event: what the agent said or did, never raw JSON. */
export function payloadSummary(e: TaskEvent): string {
  let p: unknown;
  try {
    p = JSON.parse(e.payloadJson);
  } catch {
    return oneLine(String(e.payloadJson));
  }
  if (typeof p === 'string') {
    return oneLine(p);
  }
  if (!p || typeof p !== 'object') {
    return String(p);
  }
  const frame = p as Record<string, unknown>;
  const message = frame['message'];
  const content: unknown[] =
    message &&
    typeof message === 'object' &&
    Array.isArray((message as {content?: unknown}).content)
      ? (message as {content: unknown[]}).content
      : [];
  for (const block of content) {
    const b = (block && typeof block === 'object' ? block : {}) as Record<string, unknown>;
    if (b['type'] === 'tool_use' && typeof b['name'] === 'string') {
      return `tool ${b['name']}`;
    }
    if (b['type'] === 'tool_result') {
      return 'tool result';
    }
    if (b['type'] === 'text' && typeof b['text'] === 'string') {
      return oneLine(b['text']);
    }
  }
  for (const key of ['result', 'text', 'message', 'subtype', 'error']) {
    if (typeof frame[key] === 'string') {
      return oneLine(frame[key]);
    }
  }
  return '';
}

/** A part of the session record that may never have been written. */
function absent(value: unknown): boolean {
  return (
    value === null ||
    value === undefined ||
    (typeof value === 'object' && !Object.keys(value).length)
  );
}

/** One session: its exit, the brief it was given, what it recorded and its event log. */
@Component({
  selector: 'dc-session-page',
  imports: [
    AlertComponent,
    AsyncStateComponent,
    ButtonComponent,
    CheckboxComponent,
    JsonPipe,
    PageComponent,
    RouterLink,
    SectionComponent,
    TagComponent,
    UsageComponent,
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
        emptySubMessage="This session has no detail to show yet."
        class="block"
        retryable
      >
        @if (detail(); as d) {
          @let t = d.task;
          <div class="flex flex-col gap-cmn-section-gap">
            <header class="flex min-w-0 flex-col gap-cmn-1">
              @if (t.kind === 'review_repository') {
                <p class="text-cmn-md font-medium text-text-primary">Review session</p>
              }
              <p class="flex flex-wrap gap-cmn-3 font-mono text-cmn-xs">
                @if (t.parentGoalId) {
                  <a [routerLink]="['/goals', t.parentGoalId]" class="cmn-link"
                    >goal {{ t.parentGoalId }}</a
                  >
                }
                @if (t.projectId) {
                  <a [routerLink]="['/projects', t.projectId]" class="cmn-link"
                    >project {{ t.projectId }}</a
                  >
                }
                @if (t.prUrl) {
                  <a [href]="t.prUrl" class="cmn-link" target="_blank" rel="noopener noreferrer"
                    >the PR</a
                  >
                }
              </p>
            </header>

            <dc-section heading="Exit">
              <p class="flex flex-wrap items-baseline gap-cmn-2 text-cmn-sm">
                <cmn-tag [variant]="exitVariant(t.exit ?? t.status)">{{
                  t.exit ?? t.status
                }}</cmn-tag>
                @if (t.exitDetail) {
                  <span class="whitespace-pre-wrap text-text-primary">{{ t.exitDetail }}</span>
                }
              </p>
              @if (t.error) {
                <cmn-alert variant="error"
                  ><span class="whitespace-pre-wrap">{{ t.error }}</span></cmn-alert
                >
              }
              <cmn-checkbox [checked]="exactTimes()" (changed)="exactTimes.set($event)">
                Exact times (UTC)
              </cmn-checkbox>
              <dl class="flex flex-col gap-cmn-1 font-mono text-cmn-xs text-text-secondary">
                @for (row of record(t); track row.name) {
                  <div class="flex gap-cmn-3">
                    <dt class="w-32 shrink-0">{{ row.name }}</dt>
                    <dd [attr.title]="row.title" class="min-w-0 flex-1 break-words">
                      @if (row.at) {
                        <time
                          [attr.datetime]="isoTime(row.at)"
                          [attr.title]="utcSecond(row.at)"
                          class="whitespace-nowrap"
                          >{{ exactTimes() ? utcSecond(row.at) : ago(row.at) }}</time
                        >
                      } @else {
                        {{ row.value }}
                      }
                    </dd>
                  </div>
                }
                <div class="flex gap-cmn-3">
                  <dt class="w-32 shrink-0">tokens</dt>
                  <dd class="min-w-0 flex-1"><dc-usage [usage]="d.usage" /></dd>
                </div>
              </dl>
            </dc-section>

            <dc-section heading="Brief the session was given">
              <pre
                class="cmn-code-block cmn-code-block--bare dc-code-capped"
                aria-label="Brief the session was given"
                role="group"
                tabindex="0"
                >{{ t.goal || 'not recorded' }}</pre>
            </dc-section>

            @if (d.block; as block) {
              <dc-section heading="Block">
                <p class="whitespace-pre-wrap text-cmn-sm text-text-primary">
                  {{ block.question }}
                </p>
                @if (block.options.length) {
                  <ol class="list-decimal pl-cmn-5 text-cmn-sm text-text-primary">
                    @for (option of block.options; track $index) {
                      <li>
                        {{ option }}
                        @if ($index === block.recommended) {
                          <span class="font-mono text-cmn-xs text-text-secondary">
                            — the session would take this</span
                          >
                        }
                      </li>
                    }
                  </ol>
                }
                @if (block.default && block.recommended < 0) {
                  <p class="text-cmn-sm text-text-secondary">default: {{ block.default }}</p>
                }
                @if (block.kind === 'env') {
                  <p class="text-cmn-sm text-text-secondary">environment gap: {{ block.item }}</p>
                }
              </dc-section>
            }

            @for (part of parts(); track part.title) {
              <dc-section [heading]="part.title">
                @if (part.absent) {
                  <p class="text-cmn-sm text-text-secondary">not recorded</p>
                } @else if (part.facts; as facts) {
                  <dl
                    [attr.aria-label]="part.title"
                    class="flex flex-col gap-cmn-1 font-mono text-cmn-xs text-text-secondary"
                  >
                    @for (f of facts; track f.key) {
                      <div class="flex gap-cmn-3">
                        <dt class="w-32 shrink-0">{{ f.key }}</dt>
                        <dd class="min-w-0 flex-1 break-words text-text-primary">{{ f.value }}</dd>
                      </div>
                    }
                  </dl>
                } @else {
                  <pre
                    [attr.aria-label]="part.title"
                    class="cmn-code-block cmn-code-block--bare dc-code-capped"
                    role="group"
                    tabindex="0"
                    >{{ part.text ?? (part.value | json) }}</pre>
                }
              </dc-section>
            }

            <dc-section [count]="events().length" [flush]="true" heading="Events">
              @if (eventsError(); as message) {
                <div class="flex flex-col gap-cmn-2 px-cmn-4 py-cmn-3">
                  <cmn-alert variant="error">Could not read the events: {{ message }}</cmn-alert>
                  <div>
                    <cmn-button (clicked)="loadEvents()" variant="secondary">retry</cmn-button>
                  </div>
                </div>
              }
              @if (events().length && !eventsShown()) {
                <div class="p-cmn-3">
                  <cmn-button (clicked)="eventsShown.set(true)" variant="secondary"
                    >show events</cmn-button
                  >
                </div>
              } @else {
                @for (e of events(); track e.id) {
                  <details
                    #row
                    (toggle)="setOpen(e.id, row.open)"
                    class="border-b border-border-default last:border-b-0"
                  >
                    <summary
                      class="cursor-pointer truncate px-cmn-4 py-cmn-3 font-mono text-cmn-xs text-text-secondary transition-colors duration-cmn-short ease-cmn-standard hover:bg-surface-hover focus-visible:shadow-cmn-focus-inset focus-visible:outline-none"
                    >
                      {{ eventLine(e) }}
                    </summary>
                    @if (isOpen(e.id)) {
                      <div class="px-cmn-4 pb-cmn-2">
                        <pre
                          class="cmn-code-block cmn-code-block--bare dc-code-capped"
                          role="group"
                          aria-label="Event payload"
                          tabindex="0"
                          >{{ payload(e) }}</pre>
                      </div>
                    }
                  </details>
                } @empty {
                  @if (!eventsError()) {
                    <p class="px-cmn-4 py-cmn-3 text-cmn-sm text-text-secondary">not recorded</p>
                  }
                }
                @if (cursor()) {
                  <div class="border-t border-border-default p-cmn-3">
                    <cmn-button [loading]="loadingMore()" (clicked)="more()" variant="secondary"
                      >load more</cmn-button
                    >
                  </div>
                }
              }
            </dc-section>
          </div>
        }
      </cmn-async-state>
    </cmn-page>
  `,
})
export class SessionPageComponent {
  private readonly api = inject(DevclawApiService);

  /** Events whose payload is expanded; a closed row holds no payload in the page. */
  private eventsSub: Subscription | null = null;

  private readonly open = signal<ReadonlySet<number>>(new Set());

  /** The route's `:id`. */
  public readonly id = input.required<string>();

  protected readonly feedStatus = feedStatus;

  /** Polled while the session is queued or running; its record is final once it ends. */
  protected readonly feed = liveFeed(
    id => this.api.task(id),
    POLL_MS,
    this.id,
    d => !LIVE_STATUSES.has(d.task.status)
  );
  protected readonly detail = computed(() => this.feed.state().data);
  protected readonly error = computed(() => {
    const {error, status} = this.feed.state();
    return status === NOT_FOUND ? `No such session: ${this.id()}` : error;
  });
  protected readonly parts = computed(() => {
    const d = this.detail();
    if (!d) {
      return [];
    }
    return [
      {title: 'Verify', value: d.verify as unknown},
      {title: 'Delivery', value: d.delivery as unknown},
      {title: 'Change span', value: d.change as unknown},
      {title: 'Agent output', value: d.agentOutput as unknown},
    ].map(p => ({
      ...p,
      absent: absent(p.value),
      text: typeof p.value === 'string' ? p.value : null,
      facts:
        FACT_PARTS.has(p.title) && !absent(p.value) && typeof p.value === 'object'
          ? factList(p.value)
          : null,
    }));
  });
  protected readonly events = signal<TaskEvent[]>([]);
  /** The newest events read failed (the list is then not "not recorded", it is unknown). */
  protected readonly eventsError = signal<string | null>(null);
  protected readonly cursor = signal<number | null>(null);
  protected readonly loadingMore = signal(false);
  /** The event rows render only once asked for: the page opens on the record, not the log. */
  protected readonly eventsShown = signal(false);
  protected readonly exitVariant = exitVariant;
  protected readonly ago = ago;
  protected readonly utcSecond = utcSecond;
  /** Every time on the record shows its UTC second instead of how long ago. */
  protected readonly exactTimes = signal(false);

  constructor() {
    // Read the events after the last shown whenever the session record is (re)read: once it ends
    // the record stops polling, so the events stop with it. No record (another id) starts over.
    effect(onCleanup => {
      if (this.detail()) {
        untracked(() => this.loadEvents());
      } else {
        untracked(() => {
          this.events.set([]);
          this.cursor.set(null);
          this.eventsError.set(null);
        });
      }
      onCleanup(() => this.eventsSub?.unsubscribe());
    });
  }

  /**
   * Reads the events after the newest one already shown (the first page when none): a poll
   * appends the new tail and "load more" the next page, so neither drops rows nor races the
   * other. A failure is shown with a retry, never as an empty log.
   */
  protected loadEvents(more = false): void {
    this.eventsSub?.unsubscribe();
    if (more) {
      this.loadingMore.set(true);
    }
    this.eventsSub = this.api
      .taskEvents(this.id(), this.events().at(-1)?.id ?? null, EVENT_PAGE)
      .pipe(finalize(() => this.loadingMore.set(false)))
      .subscribe({
        next: r => {
          this.events.update(ev => [...ev, ...r.events]);
          this.cursor.set(r.nextCursor);
          this.eventsError.set(null);
        },
        error: e => this.eventsError.set(errorText(e)),
      });
  }

  protected isoTime(ms: number): string {
    return new Date(ms).toISOString();
  }

  /** The record's plain facts, one `name: value` row each. */
  protected record(t: TaskRow): RecordRow[] {
    return [
      {name: 'status', value: t.status},
      {name: 'created', value: ago(t.createdAt), at: t.createdAt},
      {name: 'started', value: ago(t.startedAt), at: t.startedAt},
      {name: 'completed', value: ago(t.completedAt), at: t.completedAt},
      {
        name: 'pre-run sha',
        value: t.preRunSha ? t.preRunSha.slice(0, SHORT_SHA) : 'not recorded',
        title: t.preRunSha || undefined,
      },
      {name: 'branch', value: t.targetBranch || 'not recorded'},
      {name: 'workspace', value: t.workspaceDir},
      {name: 'delivers', value: t.deliver ? 'yes' : 'no'},
    ];
  }

  protected isOpen(id: number): boolean {
    return this.open().has(id);
  }

  /** Follows the row's native disclosure: only an open row renders its payload. */
  protected setOpen(id: number, open: boolean): void {
    if (open === this.isOpen(id)) {
      return;
    }
    this.open.update(o => {
      const next = new Set(o);
      if (open) {
        next.add(id);
      } else {
        next.delete(id);
      }
      return next;
    });
  }

  protected payload(e: TaskEvent): string {
    return prettyPayload(e.payloadJson);
  }

  /** The row's one line: type, time, source and what happened — plain text, no per-row markup. */
  protected eventLine(e: TaskEvent): string {
    return [e.type, utcSecond(e.ts), e.source, payloadSummary(e)].filter(Boolean).join(' · ');
  }

  protected more(): void {
    if (this.cursor() && !this.loadingMore()) {
      this.loadEvents(true);
    }
  }
}
