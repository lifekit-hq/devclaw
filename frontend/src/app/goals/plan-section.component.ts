import {ChangeDetectionStrategy, Component, computed, inject, input, signal} from '@angular/core';
import {FormsModule} from '@angular/forms';
import {AlertComponent, ButtonComponent, FormFieldComponent, InputComponent} from '@lifekit-hq/ui';

import {DevclawApiService, errorText} from '../api/devclaw-api.service';
import {POLL_MS} from '../api/feeds';
import {liveFeed} from '../api/live-feed';
import {SectionComponent} from '../shared/section.component';

/**
 * The planning session on the goal page: the current question round with a reply box that posts
 * to the parent issue, and, once planned, the drafted graph with Approve. Renders nothing for a
 * goal that has no plan (the route answers 404).
 */
@Component({
  selector: 'dc-plan-section',
  imports: [
    AlertComponent,
    ButtonComponent,
    FormFieldComponent,
    FormsModule,
    InputComponent,
    SectionComponent,
  ],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'contents'},
  template: `
    @if (plan(); as p) {
      <dc-section heading="Planning">
        <p class="font-mono text-cmn-xs text-text-secondary">
          {{ p.state }} · round {{ p.round }} of {{ p.maxRounds }}
        </p>
        @if (p.state === 'clarifying' && p.questions) {
          <pre class="cmn-code-block cmn-code-block--bare whitespace-pre-wrap">{{
            p.questions
          }}</pre>
          @if (p.awaitingReply) {
            <div class="flex flex-wrap items-end gap-cmn-2">
              <cmn-form-field
                [ngModel]="reply()"
                [disabled]="busy()"
                (ngModelChange)="reply.set($event)"
                class="min-w-0 flex-1 basis-64"
                label="Your answer"
              >
                <cmn-input placeholder="answers, posted on the parent issue" enterkeyhint="send" />
              </cmn-form-field>
              <cmn-button [disabled]="busy() || !reply().trim()" (clicked)="sendReply()">
                Send answer
              </cmn-button>
            </div>
          } @else {
            <p class="text-cmn-sm text-text-secondary">
              Answered; the next round is being drafted.
            </p>
          }
        }
        @if (p.state === 'planned' && p.graph; as graph) {
          <ol class="flex flex-col gap-cmn-2 text-cmn-sm" aria-label="The drafted graph">
            @for (issue of graph; track issue.key) {
              <li class="flex flex-col gap-cmn-1">
                <span class="font-medium text-text-primary"
                  >{{ issue.key }} — {{ issue.title }}</span
                >
                @if (issue.blocked_by.length) {
                  <span class="font-mono text-cmn-xs text-text-secondary"
                    >blocked by {{ issue.blocked_by.join(', ') }}</span
                  >
                }
                <ul class="list-disc pl-cmn-4 text-text-secondary">
                  @for (clause of issue.done_when; track clause) {
                    <li>{{ clause }}</li>
                  }
                </ul>
              </li>
            }
          </ol>
          @if (p.findings.length) {
            <cmn-alert variant="error"
              >The drafted graph has open findings; it cannot be approved yet.</cmn-alert
            >
          }
          <div>
            <cmn-button [disabled]="busy() || p.findings.length > 0" (clicked)="approve()">
              Approve
            </cmn-button>
          </div>
        }
        @if (error(); as message) {
          <cmn-alert variant="error">{{ message }}</cmn-alert>
        }
      </dc-section>
    }
  `,
})
export class PlanSectionComponent {
  private readonly api = inject(DevclawApiService);
  private readonly verbError = signal<string | null>(null);

  public readonly goalId = input.required<string>();

  protected readonly feed = liveFeed(id => this.api.plan(id), POLL_MS, this.goalId);
  protected readonly plan = computed(() => this.feed.state().data);
  protected readonly reply = signal('');
  protected readonly busy = signal(false);
  protected readonly error = computed(() => this.verbError());

  protected sendReply(): void {
    const text = this.reply().trim();
    if (text) {
      this.run(this.api.planReply(this.goalId(), text), () => this.reply.set(''));
    }
  }

  protected approve(): void {
    this.run(this.api.planApprove(this.goalId()));
  }

  private run(
    call: ReturnType<DevclawApiService['planApprove']>,
    done = (): void => undefined
  ): void {
    this.busy.set(true);
    this.verbError.set(null);
    call.subscribe({
      next: () => {
        this.busy.set(false);
        done();
        this.feed.reload();
      },
      error: (e: unknown) => {
        this.busy.set(false);
        this.verbError.set(errorText(e));
      },
    });
  }
}
