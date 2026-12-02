import {ChangeDetectionStrategy, Component, computed, inject, input} from '@angular/core';
import {TagComponent, type TagVariant} from '@lifekit-hq/ui';

import {DevclawApiService} from '../api/devclaw-api.service';
import {POLL_MS} from '../api/feeds';
import {liveFeed} from '../api/live-feed';
import {type NodeStatus, placeGraph} from './goal-graph';

const H = 64;
const GAP_X = 4; // percent of the width
const GAP_Y = 24;
const HALF = 2;
const FULL = 100;

const VARIANT: Record<NodeStatus, TagVariant> = {
  merged: 'success',
  'in PR': 'info',
  ready: 'warning',
  queued: 'neutral',
  blocked: 'error',
};

/**
 * The planned task graph: one card per sub-issue, a line per `blocked_by` edge. A layer is a row
 * of cards, a blocked card sits below its blockers, and the whole drawing fits its container.
 */
@Component({
  selector: 'dc-goal-graph',
  imports: [TagComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {class: 'block'},
  template: `
    @if (placed(); as g) {
      <div [style.height.px]="height()" class="relative" role="group" aria-label="Task graph">
        <svg
          [attr.viewBox]="'0 0 100 ' + height()"
          preserveAspectRatio="none"
          class="absolute inset-0 h-full w-full text-text-secondary"
          aria-hidden="true"
        >
          @for (e of paths(); track e.key) {
            <path
              [attr.d]="e.d"
              fill="none"
              stroke="currentColor"
              stroke-width="1.5"
              vector-effect="non-scaling-stroke"
            />
          }
        </svg>
        @for (n of g.nodes; track n.number) {
          <a
            [style.left.%]="x(n.row)"
            [style.top.px]="y(n.layer)"
            [style.width.%]="width()"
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
    }
  `,
})
export class GoalGraphComponent {
  private readonly api = inject(DevclawApiService);

  public readonly goalId = input.required<string>();

  protected readonly h = H;
  protected readonly feed = liveFeed(id => this.api.goalGraph(id), POLL_MS, this.goalId);
  protected readonly placed = computed(() => {
    const graph = this.feed.state().data;
    return graph?.nodes.length ? placeGraph(graph) : null;
  });
  /** A card's width, in percent: the widest layer's cards share the row. */
  protected readonly width = computed(() => {
    const cols = this.placed()?.rows ?? 1;
    return (FULL - (cols - 1) * GAP_X) / cols;
  });
  protected readonly height = computed(() => (this.placed()?.layers ?? 0) * (H + GAP_Y) - GAP_Y);
  protected readonly paths = computed(() =>
    (this.placed()?.edges ?? []).map(e => {
      const x1 = this.x(e.from.row) + this.width() / HALF;
      const y1 = this.y(e.from.layer) + H;
      const x2 = this.x(e.to.row) + this.width() / HALF;
      const y2 = this.y(e.to.layer);
      const mid = (y1 + y2) / HALF;
      return {
        key: `${e.from.number}-${e.to.number}`,
        d: `M${x1} ${y1} C${x1} ${mid} ${x2} ${mid} ${x2} ${y2}`,
      };
    })
  );

  /** A card's left edge, in percent, from its place in its layer. */
  protected x(row: number): number {
    return row * (this.width() + GAP_X);
  }

  protected y(layer: number): number {
    return layer * (H + GAP_Y);
  }

  protected variant(status: NodeStatus): TagVariant {
    return VARIANT[status];
  }
}
