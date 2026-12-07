import { INDENT } from "content-editor/containers"
import { qsa } from "content-editor/utils"

// Fraction of an indentation the pointer has to move sideways before the
// depth changes, so that dragging slightly askew keeps the depth
const DEPTH_THRESHOLD = 0.7

/*
 * DRAG & DROP
 *
 * Makes order-machine inlines draggable and handles reordering on drop,
 * including moving whole containers and the selected multi-selection. Auto-scrolls
 * the window while dragging near the viewport edges. Single instance; depends on
 * ``machine`` (ordering) and ``containers`` (nesting).
 *
 * The drop position is determined by the pointer's vertical position. With
 * containers, the pointer's horizontal movement since grabbing the inline
 * chooses the depth within the range allowed at that position: dragging
 * straight down keeps the depth, moving left by one indentation outdents by
 * one level. With closer-based sections, sections may still be open at the
 * end of a region; there, the horizontal movement decides how many of them
 * the dropped inlines are moved out of. The required closing plugins are
 * added automatically.
 */
export class DragDrop {
  constructor(ContentEditor, machine, containers) {
    this.ContentEditor = ContentEditor
    this.machine = machine
    this.containers = containers
    this.dragging = null
    this.clientY = null
    this.grabOffset = 0
    this.grabDepth = 0

    if (ContentEditor.allowChange) {
      this.bindDragHandlers()
    }
  }

  // The depth the dragged inline would have with its left edge where the
  // pointer moved it. ``over`` is an inline at ``overDepth``.
  pointerDepth(e, over, overDepth) {
    const base = over.getBoundingClientRect().left - INDENT * overDepth
    const moved = (e.clientX - this.grabOffset - base) / INDENT - this.grabDepth
    const levels = Math.floor(Math.abs(moved) + 1 - DEPTH_THRESHOLD)
    return this.grabDepth + Math.sign(moved) * levels
  }

  shouldInsertAfter(inline, clientY) {
    const rect = inline.getBoundingClientRect()
    const yMid = rect.y + rect.height / 2 + 5 // Compensate for margin
    return clientY > yMid
  }

  startMouseMonitor() {
    const updater = (e) => {
      this.clientY = e.clientY
    }
    window.addEventListener("mousemove", updater)
    window.addEventListener("dragover", updater)

    const interval = setInterval(() => {
      const { clientY } = this
      if (clientY && clientY / window.innerHeight < 0.1) {
        window.scrollBy(0, -10)
      } else if (clientY && clientY / window.innerHeight > 0.9) {
        window.scrollBy(0, 10)
      }
    }, 10)

    return () => {
      window.removeEventListener("mousemove", updater)
      window.removeEventListener("dragover", updater)
      clearInterval(interval)
    }
  }

  // The selected inlines together with the contents of selected containers.
  // The selection survives switching regions, so only the current region's
  // inlines are moved.
  movingInlines() {
    const moving = new Set()
    for (const el of qsa(
      `.order-machine .inline-related.selected[data-region="${this.ContentEditor.currentRegion}"]`,
    )) {
      moving.add(el)
      for (const child of this.containers.descendants(el)) moving.add(child)
    }
    return moving
  }

  // Determine where the dragged inlines would be dropped. ``over`` is the
  // visible inline used for the drop indicator, ``anchor`` the inline the
  // dragged inlines are inserted next to and ``close`` the number of open
  // sections which have to be closed first.
  dropTarget(e) {
    const visible = this.machine
      .findInlinesInOrder()
      .filter((el) => !el.classList.contains("content-editor-hide"))
    if (!visible.length) return null

    let over =
      visible.find(
        (el) => e.clientY < el.getBoundingClientRect().bottom + 8, // Half the margin
      ) || visible[visible.length - 1]
    let after = this.shouldInsertAfter(over, e.clientY)

    // Before an inline is the same position as after the previous inline;
    // only use the latter so that each gap has exactly one indicator.
    const index = visible.indexOf(over)
    if (!after && index > 0) {
      over = visible[index - 1]
      after = true
    }

    // Dropping after a collapsed container moves the inlines after it.
    const anchor =
      (after &&
        over.classList.contains("collapsed") &&
        this.containers.descendants(over).at(-1)) ||
      over
    const depth = this.containers.depthMap.get(over) || 0

    if (this.ContentEditor.usesDepth) {
      return this.depthDropTarget(e, over, after ? anchor : null, depth)
    }

    const moving = this.movingInlines()
    const remaining = this.machine
      .findInlinesInOrder()
      .filter((el) => !moving.has(el))
    const anchorOrder = +anchor.style.order
    const atEnd =
      after && !remaining.some((el) => +el.style.order > anchorOrder)

    // Section openers and closers change the depth after them
    let close = 0
    let targetDepth = after
      ? Math.max(
          0,
          (this.containers.depthMap.get(anchor) || 0) +
            this.containers.sectionsOf(anchor),
        )
      : depth
    if (atEnd && this.containers.closerPlugin()) {
      const open = this.containers.depthAfter(remaining)
      targetDepth = Math.min(
        open,
        Math.max(0, this.pointerDepth(e, over, depth)),
      )
      close = open - targetDepth
    }

    return {
      over,
      anchor,
      after,
      close,
      offset: INDENT * (targetDepth - depth),
    }
  }

  // The drop target with containers: the dragged inlines are inserted after
  // ``previous`` (or before ``next``), the remaining inlines directly before and
  // after the gap. ``anchor`` is the inline the gap follows, if any.
  depthDropTarget(e, over, anchor, overDepth) {
    const moving = this.movingInlines()
    const anchorOrder = anchor ? +anchor.style.order : Number.NEGATIVE_INFINITY
    const remaining = this.machine
      .findInlinesInOrder()
      .filter((el) => !moving.has(el))
    const previous = remaining
      .filter((el) => +el.style.order <= anchorOrder)
      .at(-1)
    const next = remaining.find((el) => +el.style.order > anchorOrder)

    // Dropping never splits a container, so the next inline keeps its parent
    const depthOf = (el) => this.containers.depthMap.get(el) || 0
    const minimum = next ? depthOf(next) : 0
    const maximum = previous
      ? depthOf(previous) + (this.containers.isContainer(previous) ? 1 : 0)
      : 0
    const depth = Math.max(
      minimum,
      Math.min(maximum, this.pointerDepth(e, over, overDepth)),
    )

    return {
      over,
      after: Boolean(anchor),
      previous,
      next,
      depth,
      offset: INDENT * (depth - overDepth),
    }
  }

  // Move the dragged subtrees to the drop target. The roots end up at the
  // target depth, their descendants keep their relative depth.
  dropAtDepth(target, moving) {
    const containers = this.containers
    const roots = [...moving].filter(
      (el) =>
        !containers.ancestorsOf(el).some((ancestor) => moving.has(ancestor)),
    )
    const depths = new Map()
    for (const root of roots) {
      const delta = target.depth - containers.depthOf(root)
      for (const el of [root, ...containers.descendants(root)]) {
        depths.set(el, containers.depthOf(el) + delta)
      }
    }

    const anchor = target.previous || target.next
    if (anchor) {
      const after = Boolean(target.previous)
      const toMove = [...moving].map((el) => [el, +el.style.order])
      toMove.sort((a, b) => (after ? -1 : 1) * (a[1] - b[1]))
      for (const row of toMove) {
        this.machine.insertAdjacent(row[0], anchor, after)
      }
    }
    for (const [el, depth] of depths) containers.setDepth(el, depth)

    // Keep the inlines visible if they moved into a collapsed container
    for (const root of roots) {
      for (const el of containers.ancestorsOf(root)) {
        el.classList.remove("collapsed")
      }
    }
    this.machine.updateContainers()
  }

  clearDragover() {
    for (const el of qsa(".fs-dragover")) {
      el.classList.remove("fs-dragover", "fs-dragover--after")
      el.style.removeProperty("--fs-dragover-offset")
    }
  }

  bindDragHandlers() {
    const orderMachine = this.machine.orderMachine
    let cancelMouseMonitor

    orderMachine.addEventListener("dragstart", (e) => {
      // Only handle events from [draggable] elements
      if (!e.target.closest("h3[draggable]")) return

      this.dragging = e.target.closest(".inline-related")
      this.dragging.classList.add("fs-dragging", "selected")
      this.grabOffset = e.clientX - this.dragging.getBoundingClientRect().left
      this.grabDepth = this.containers.depthMap.get(this.dragging) || 0

      e.dataTransfer.dropEffect = "move"
      e.dataTransfer.effectAllowed = "move"
      e.dataTransfer.setData("text/plain", "")

      cancelMouseMonitor = this.startMouseMonitor()
    })
    orderMachine.addEventListener("dragend", () => {
      this.dragging = null
      this.clientY = null
      for (const el of qsa(".fs-dragging")) el.classList.remove("fs-dragging")
      this.clearDragover()
      for (const el of qsa(".order-machine .inline-related.selected")) {
        el.classList.remove("selected")
      }
      cancelMouseMonitor?.()
      cancelMouseMonitor = null
    })

    orderMachine.addEventListener("dragenter", (e) => {
      if (this.dragging) e.preventDefault()
    })
    orderMachine.addEventListener("dragover", (e) => {
      if (!this.dragging) return
      e.preventDefault()
      this.clearDragover()
      const target = this.dropTarget(e)
      if (!target) return
      target.over.classList.add("fs-dragover")
      target.over.classList.toggle("fs-dragover--after", target.after)
      if (target.offset) {
        target.over.style.setProperty(
          "--fs-dragover-offset",
          `${target.offset}px`,
        )
      }
    })

    orderMachine.addEventListener("drop", (e) => {
      if (!this.dragging) return
      e.preventDefault()
      const target = this.dropTarget(e)
      const moving = this.movingInlines()
      this.dragging = null
      if (!target) return

      if (this.ContentEditor.usesDepth) {
        this.dropAtDepth(target, moving)
        this.markDropped(moving)
        return
      }

      let { anchor, after } = target
      if (target.close) {
        this.ContentEditor._insertBefore = null
        const closer = this.containers.closerPlugin()
        for (let i = 0; i < target.close; ++i) {
          this.ContentEditor.addContent(closer.prefix)
        }
        // The closers have been added at the end of the region
        anchor = this.machine
          .findInlinesInOrder()
          .filter((el) => !moving.has(el))
          .at(-1)
        after = true
      } else if (moving.has(anchor)) {
        return
      }

      const toMove = [...moving].map((el) => [el, +el.style.order])
      toMove.sort((a, b) => (after ? -1 : 1) * (a[1] - b[1]))
      for (const row of toMove) {
        this.machine.insertAdjacent(row[0], anchor, after)
      }

      this.machine.updateContainers()
      this.markDropped(moving)
    })
  }

  // Briefly highlight the dropped inlines so that it is visible where they
  // ended up. Hidden inlines are skipped, their animation would only start
  // when they are shown.
  markDropped(inlines) {
    for (const el of inlines) {
      if (el.classList.contains("content-editor-hide")) continue
      el.classList.remove("fs-dropped")
      void el.offsetWidth // Restart the animation
      el.classList.add("fs-dropped")
      el.addEventListener(
        "animationend",
        () => el.classList.remove("fs-dropped"),
        { once: true },
      )
    }
  }

  ensureDraggable(inline) {
    if (
      !this.ContentEditor.allowChange ||
      inline.classList.contains("empty-form")
    )
      return

    for (const handle of qsa(":scope > h3, .card-title", inline)) {
      handle.setAttribute("draggable", true) // Default admin, Jazzmin
    }
  }
}
