import {ChangeDetectionStrategy, Component, computed, inject, input} from '@angular/core';
import {TagComponent, type TagVariant} from '@lifekit-hq/ui';

import {DevclawApiService} from '../api/devclaw-api.service';
import {POLL_MS} from '../api/feeds';
import {liveFeed} from '../api/live-feed';
import {type NodeStatus, placeGraph} from './goal-graph';

const W = 200;
const H = 64;
const GAP_X = 56;
const GAP_Y = 16;
const HALF = 2;

const VARIANT: Record<NodeStatus, TagVariant> = {
  merged: 'success',
  'in PR': 'info',
  ready: 'warning',
  queued: 'neutral',
  blocked: 'error',
};

/** The planned task graph: one card per sub-issue, an arrow per `blocked_by` edge. */
@Component({
  selector: 'dc-goal-graph',
  imports: [TagComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `
    @if (placed(); as g) {
      <div class="overflow-x-auto" role="group" aria-label="Task graph">
        <div [style.width.px]="width()" [style.height.px]="height()" class="relative">
          <svg
            [attr.width]="width()"
            [attr.height]="height()"
            class="absolute inset-0 text-text-secondary"
            aria-hidden="true"
          >
            @for (e of paths(); track e.key) {
              <path [attr.d]="e.d" fill="none" stroke="currentColor" stroke-width="1.5" />
            }
          </svg>
          @for (n of g.nodes; track n.number) {
            <a
              [style.left.px]="x(n.layer)"
              [style.top.px]="y(n.row)"
              [style.width.px]="w"
              [style.height.px]="h"
              [attr.data-status]="n.status"
              [attr.data-node]="n.number"
              [href]="n.pr?.url ?? null"
              class="absolute flex flex-col justify-between rounded-cmn-md border border-border-default bg-surface-bg px-cmn-3 py-cmn-2 text-cmn-xs"
              target="_blank"
              rel="noopener noreferrer"
            >
              <span class="truncate text-text-primary">#{{ n.number }} {{ n.title }}</span>
              <cmn-tag [variant]="variant(n.status)">{{ n.status }}</cmn-tag>
            </a>
          }
        </div>
      </div>
    }
  `,
})
export class GoalGraphComponent {
  private readonly api = inject(DevclawApiService);

  public readonly goalId = input.required<string>();

  protected readonly w = W;
  protected readonly h = H;
  protected readonly feed = liveFeed(id => this.api.goalGraph(id), POLL_MS, this.goalId);
  protected readonly placed = computed(() => {
    const graph = this.feed.state().data;
    return graph?.nodes.length ? placeGraph(graph) : null;
  });
  protected readonly width = computed(() => (this.placed()?.layers ?? 0) * (W + GAP_X) - GAP_X);
  protected readonly height = computed(() => (this.placed()?.rows ?? 0) * (H + GAP_Y) - GAP_Y);
  protected readonly paths = computed(() =>
    (this.placed()?.edges ?? []).map(e => {
      const x1 = this.x(e.from.layer) + W;
      const y1 = this.y(e.from.row) + H / HALF;
      const x2 = this.x(e.to.layer);
      const y2 = this.y(e.to.row) + H / HALF;
      const mid = (x1 + x2) / HALF;
      return {
        key: `${e.from.number}-${e.to.number}`,
        d: `M${x1} ${y1} C${mid} ${y1} ${mid} ${y2} ${x2} ${y2}`,
      };
    })
  );

  protected x(layer: number): number {
    return layer * (W + GAP_X);
  }

  protected y(row: number): number {
    return row * (H + GAP_Y);
  }

  protected variant(status: NodeStatus): TagVariant {
    return VARIANT[status];
  }
}
