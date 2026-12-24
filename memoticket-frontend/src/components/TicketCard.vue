<template>
  <div class="ticket-card" :class="['tpl-' + tpl, { editable }]" :style="cardStyle" ref="cardRef" @click="$emit('click')">
    <!-- structural overlays -->
    <div v-if="tpl==='classic' || tpl==='film'" class="tear-v" :style="{ left: tearLeft + '%' }">
      <span class="tear-notch top"></span>
      <span class="tear-notch bottom"></span>
    </div>
    <div v-if="tpl==='stub'" class="tear-h" :style="{ top: tearTop + '%' }">
      <span class="tear-notch left"></span>
      <span class="tear-notch right"></span>
    </div>
    <div v-if="tpl==='postcard'" class="tear-v" :style="{ left: '28%' }">
      <span class="tear-notch top"></span>
      <span class="tear-notch bottom"></span>
    </div>

    <div v-if="tpl==='stub'" class="barcode-area">
      <div class="barcode-lines"><span v-for="n in 24" :key="n" :style="{width: (n%3===0?3:1)+'px'}"></span></div>
      <div class="barcode-text">NO. {{ ticket.id || '000000' }}</div>
    </div>
    <div v-if="tpl==='classic'" class="stub-label">STUB</div>
    <div v-if="tpl==='film'" class="stub-label right">ADMIT ONE</div>
    <div v-if="tpl==='postcard'" class="stub-label left">副券</div>

    <div
      v-for="el in resolvedElements"
      :key="el.id"
      class="ticket-el"
      :class="{ selected: editable && selectedId===el.id, dragging: editable && draggingId===el.id }"
      :style="elStyle(el)"
      @mousedown.stop.prevent="editable && startDrag($event, el)"
      @click.stop="editable && $emit('select', el.id)"
    >
      <template v-if="el.kind==='rating'">
        <span class="stars">{{ '★'.repeat(Number(ticket.rating||0)) }}{{ '☆'.repeat(Math.max(0,5-Number(ticket.rating||0))) }}</span>
      </template>
      <template v-else>{{ resolveText(el) }}</template>
      <span v-if="editable && selectedId===el.id" class="resize-hint">拖动</span>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  ticket: { type: Object, default: () => ({}) },
  modelValue: { type: Array, default: null },
  editable: { type: Boolean, default: false },
  selectedId: { type: String, default: '' }
})
const emit = defineEmits(['update:modelValue', 'select', 'click'])

const cardRef = ref(null)
const draggingId = ref('')
const dragState = ref(null)

const tpl = computed(() => props.ticket?.template || 'classic')
const tearLeft = computed(() => tpl.value === 'film' ? 74 : 70) // main:stub ~2.3:1 / 3:1
const tearTop = computed(() => 68) // main top : stub bottom ~2.3:1
const fontMap = (v) => ({ serif: '"Georgia","Songti SC","SimSun",serif', kai: '"KaiTi","STKaiti",serif', mono: '"Consolas","Courier New",monospace', cute: '"Microsoft YaHei","PingFang SC",sans-serif', default: '"Microsoft YaHei","PingFang SC",sans-serif' }[v] || v || '"Microsoft YaHei","PingFang SC",sans-serif')

const cardStyle = computed(() => {
  const t = props.ticket || {}
  const isDark = tpl.value === 'film'
  const baseBg = tpl.value === 'film' ? '#f6f1e8' : (tpl.value === 'stub' ? '#fbf7ef' : (tpl.value === 'postcard' ? '#f7f4ee' : '#fffaf2'))
  const style = {
    fontFamily: fontMap(t.fontFamily),
    backgroundColor: baseBg,
  }
  if (t.bgImage) {
    const overlay = isDark ? 'rgba(30,24,20,0.35)' : 'rgba(255,255,255,0.68)'
    style.backgroundImage = `linear-gradient(${overlay}, ${overlay}), url(${t.bgImage})`
    style.backgroundSize = 'cover'
    style.backgroundPosition = 'center'
  }
  return style
})

const defaultElements = computed(() => {
  const t = props.ticket || {}
  const main = t.titleColor || '#2f2a25'
  const sub = t.bodyColor || '#666055'
  if (tpl.value === 'classic') {
    // 图1：横向门票，主票左、副券右，竖向虚线，左右锯齿
    return [
      { id:'type', kind:'type', x:5, y:8, w:40, fontSize:12, color:'#b07a4a', fontFamily:t.fontFamily||'default', fontWeight:700, align:'left' },
      { id:'title', kind:'title', x:5, y:24, w:58, fontSize:30, color:main, fontFamily:t.fontFamily||'default', fontWeight:700, align:t.textAlign||'left' },
      { id:'content', kind:'content', x:5, y:46, w:58, fontSize:14, color:sub, fontFamily:t.fontFamily||'default', fontWeight:400, align:t.textAlign||'left' },
      { id:'date', kind:'date', x:5, y:74, w:28, fontSize:12, color:sub, fontFamily:t.fontFamily||'default', fontWeight:400, align:'left' },
      { id:'venue', kind:'venue', x:34, y:74, w:30, fontSize:12, color:sub, fontFamily:t.fontFamily||'default', fontWeight:400, align:'left' },
      { id:'folder', kind:'folder', x:74, y:72, w:20, fontSize:12, color:'#8a7a68', fontFamily:t.fontFamily||'default', fontWeight:400, align:'left' },
      { id:'author', kind:'author', x:74, y:24, w:20, fontSize:12, color:'#8a7a68', fontFamily:t.fontFamily||'default', fontWeight:500, align:'left' },
    ]
  }
  if (tpl.value === 'film') {
    // 图3：长条歌词/文艺票，主左副右窄，竖虚线，仅右端锯齿
    return [
      { id:'type', kind:'type', x:6, y:10, w:35, fontSize:12, color:'#a07a52', fontFamily:t.fontFamily||'serif', fontWeight:600, align:'left' },
      { id:'title', kind:'title', x:6, y:28, w:62, fontSize:34, color:main, fontFamily:t.fontFamily||'kai', fontWeight:700, align:t.textAlign||'left' },
      { id:'content', kind:'content', x:6, y:52, w:62, fontSize:14, color:sub, fontFamily:t.fontFamily||'serif', fontWeight:400, align:t.textAlign||'left' },
      { id:'date', kind:'date', x:6, y:80, w:28, fontSize:12, color:sub, fontFamily:t.fontFamily||'serif', fontWeight:400, align:'left' },
      { id:'venue', kind:'venue', x:36, y:80, w:30, fontSize:12, color:sub, fontFamily:t.fontFamily||'serif', fontWeight:400, align:'left' },
      { id:'folder', kind:'folder', x:77, y:74, w:18, fontSize:11, color:'#8a7a68', fontFamily:t.fontFamily||'serif', fontWeight:400, align:'left' },
    ]
  }
  if (tpl.value === 'stub') {
    // 图2：竖版纪念票，主上副下，票夹/作者/类型在上方，日期与地点各占一行，底部为副券条码区
    return [
      { id:'folder', kind:'folder', x:8, y:4, w:84, fontSize:12, color:'#7a6a58', fontFamily:t.fontFamily||'serif', fontWeight:400, align:'left' },
      { id:'author', kind:'author', x:8, y:10, w:84, fontSize:12, color:'#7a6a58', fontFamily:t.fontFamily||'serif', fontWeight:400, align:'left' },
      { id:'type', kind:'type', x:8, y:17, w:84, fontSize:12, color:'#8a6a4a', fontFamily:t.fontFamily||'serif', fontWeight:700, align:'left' },
      { id:'title', kind:'title', x:8, y:23, w:84, fontSize:28, color:main, fontFamily:t.fontFamily||'serif', fontWeight:700, align:t.textAlign||'center' },
      { id:'content', kind:'content', x:8, y:36, w:84, fontSize:14, color:sub, fontFamily:t.fontFamily||'serif', fontWeight:400, align:t.textAlign||'center' },
      { id:'date', kind:'date', x:8, y:55, w:84, fontSize:12, color:sub, fontFamily:t.fontFamily||'serif', fontWeight:400, align:'left' },
      { id:'venue', kind:'venue', x:8, y:61, w:84, fontSize:12, color:sub, fontFamily:t.fontFamily||'serif', fontWeight:400, align:'left' },
    ]
  }
  // postcard => 图1变体：副券左 + 主票右
  return [
    { id:'type', kind:'type', x:34, y:8, w:40, fontSize:12, color:'#8a6a4a', fontFamily:t.fontFamily||'default', fontWeight:700, align:'left' },
    { id:'title', kind:'title', x:34, y:24, w:58, fontSize:30, color:main, fontFamily:t.fontFamily||'default', fontWeight:700, align:t.textAlign||'left' },
    { id:'content', kind:'content', x:34, y:46, w:58, fontSize:14, color:sub, fontFamily:t.fontFamily||'default', fontWeight:400, align:t.textAlign||'left' },
    { id:'date', kind:'date', x:34, y:74, w:28, fontSize:12, color:sub, fontFamily:t.fontFamily||'default', fontWeight:400, align:'left' },
    { id:'venue', kind:'venue', x:62, y:74, w:30, fontSize:12, color:sub, fontFamily:t.fontFamily||'default', fontWeight:400, align:'left' },
    { id:'folder', kind:'folder', x:6, y:72, w:18, fontSize:12, color:'#8a7a68', fontFamily:t.fontFamily||'default', fontWeight:400, align:'left' },
    { id:'author', kind:'author', x:6, y:24, w:18, fontSize:12, color:'#8a7a68', fontFamily:t.fontFamily||'default', fontWeight:400, align:'left' },
  ]
})

const isLegacyStubLayout = (els) => {
  if (tpl.value !== 'stub' || !Array.isArray(els) || !els.length) return false
  const byKind = Object.fromEntries(els.map((e) => [e.kind, e]))
  return Number(byKind.folder?.y ?? 0) >= 75 && Number(byKind.author?.y ?? 0) >= 75
}
const resolvedElements = computed(() => {
  if (!props.modelValue || !props.modelValue.length || isLegacyStubLayout(props.modelValue)) {
    return defaultElements.value
  }
  return props.modelValue
})

const resolveText = (el) => {
  const t = props.ticket || {}
  const map = {
    type: t.type || '体验类型',
    title: t.title || '票根标题',
    content: t.content || '记录这次体验的感受...',
    date: t.eventDate ? `日期 ${t.eventDate}` : '日期 未记录',
    venue: t.venue ? `地点 ${t.venue}` : '地点 未记录',
    folder: `📁 ${t.folderName || '默认票夹'}`,
    author: t.authorName ? `@${t.authorName}` : 'MEMO TICKET'
  }
  if (el.kind === 'custom') return el.text || '自定义文字'
  return map[el.kind] ?? el.text ?? ''
}

const elStyle = (el) => ({
  left: (el.x ?? 5) + '%',
  top: (el.y ?? 5) + '%',
  width: (el.w ?? 90) + '%',
  fontSize: (el.fontSize ?? 14) + 'px',
  color: el.color || '#303133',
  fontFamily: fontMap(el.fontFamily || props.ticket?.fontFamily),
  fontWeight: el.fontWeight || 400,
  fontStyle: el.italic ? 'italic' : 'normal',
  textAlign: el.align || 'left',
  lineHeight: 1.5,
  cursor: props.editable ? 'move' : 'inherit',
  zIndex: props.selectedId === el.id ? 5 : 2
})

const startDrag = (e, el) => {
  emit('select', el.id)
  const rect = cardRef.value?.getBoundingClientRect()
  if (!rect) return
  draggingId.value = el.id
  dragState.value = { id: el.id, startX: e.clientX, startY: e.clientY, ox: Number(el.x||0), oy: Number(el.y||0), rectW: rect.width, rectH: rect.height }
  window.addEventListener('mousemove', onMove)
  window.addEventListener('mouseup', onUp)
}
const onMove = (e) => {
  const s = dragState.value
  if (!s || !props.modelValue) return
  const dx = ((e.clientX - s.startX) / s.rectW) * 100
  const dy = ((e.clientY - s.startY) / s.rectH) * 100
  const nx = Math.min(92, Math.max(0, +(s.ox + dx).toFixed(2)))
  const ny = Math.min(92, Math.max(0, +(s.oy + dy).toFixed(2)))
  const next = props.modelValue.map(it => it.id === s.id ? { ...it, x: nx, y: ny } : it)
  emit('update:modelValue', next)
}
const onUp = () => {
  draggingId.value = ''
  dragState.value = null
  window.removeEventListener('mousemove', onMove)
  window.removeEventListener('mouseup', onUp)
}
</script>

<style scoped>
.ticket-card { position: relative; width: 100%; max-width: 404px; min-height: 300px; margin: 0 auto; overflow: visible; background: #fffaf2; box-shadow: 0 10px 24px rgba(90,60,30,.10); }
.ticket-card.editable { user-select: none; }
.ticket-el { position: absolute; white-space: pre-wrap; word-break: break-word; padding: 2px 4px; border-radius: 4px; }
.ticket-el.selected { outline: 1px dashed #409eff; background: rgba(64,158,255,.06); }
.resize-hint { position:absolute; right:-2px; top:-18px; font-size:10px; color:#409eff; background:#fff; padding:0 4px; border-radius:4px; border:1px solid #cfe5ff; }

/* 图1：横向门票，宽高约5:1，主票左副券右，竖虚线撕口，左右两端锯齿，上下平直 */
.ticket-card.tpl-classic {
  aspect-ratio: 50 / 10;
  min-height: 180px;
  border-top: 1px solid #e5d7c2;
  border-bottom: 1px solid #e5d7c2;
  background:
    radial-gradient(circle at 0 10px, transparent 0 5px, #f5f7fb 5.5px) 0 0 / 12px 20px repeat-y,
    radial-gradient(circle at 100% 10px, transparent 0 5px, #f5f7fb 5.5px) 100% 0 / 12px 20px repeat-y,
    linear-gradient(#fffaf2, #fffaf2);
  padding: 0 10px;
}
/* 图3：长条票，宽高约5.2:1，主左副右窄，竖虚线，仅右端锯齿，上下平直 */
.ticket-card.tpl-film {
  aspect-ratio: 52 / 10;
  min-height: 170px;
  border-top: 1px solid #ddd2bf;
  border-bottom: 1px solid #ddd2bf;
  border-left: 1px solid #ddd2bf;
  background:
    radial-gradient(circle at 100% 10px, transparent 0 5px, #f5f7fb 5.5px) 100% 0 / 12px 20px repeat-y,
    linear-gradient(#f8f3ea, #f8f3ea);
  padding-right: 10px;
}
/* 图2：竖版纪念票＝横版票根竖过来（宽=横版高 180，高=横版宽 424），主上副下，横向虚线，上下锯齿 */
.ticket-card.tpl-stub {
  box-sizing: border-box;
  aspect-ratio: 180 / 424;
  min-height: 424px;
  max-width: 180px;
  margin: 0 auto;
  border-left: 1px solid #ddd2bf;
  border-right: 1px solid #ddd2bf;
  background:
    radial-gradient(circle at 10px 0, transparent 0 5px, #f5f7fb 5.5px) 0 0 / 20px 12px repeat-x,
    radial-gradient(circle at 10px 100%, transparent 0 5px, #f5f7fb 5.5px) 0 100% / 20px 12px repeat-x,
    linear-gradient(#fbf7ef, #fbf7ef);
  padding: 10px 0;
}
/* 变体：副券左 + 主票右，横向门票 */
.ticket-card.tpl-postcard {
  aspect-ratio: 50 / 10;
  min-height: 180px;
  border-top: 1px solid #ddd8cf;
  border-bottom: 1px solid #ddd8cf;
  background:
    radial-gradient(circle at 0 10px, transparent 0 5px, #f5f7fb 5.5px) 0 0 / 12px 20px repeat-y,
    radial-gradient(circle at 100% 10px, transparent 0 5px, #f5f7fb 5.5px) 100% 0 / 12px 20px repeat-y,
    linear-gradient(#f7f4ee, #f7f4ee);
  padding: 0 10px;
}

/* tear lines */
.tear-v { position:absolute; top:6%; bottom:6%; width:0; border-left:2px dashed rgba(140,120,95,.55); z-index:2; }
.tear-h { position:absolute; left:6%; right:6%; height:0; border-top:2px dashed rgba(140,120,95,.55); z-index:2; }
.tear-notch { position:absolute; width:18px; height:18px; background:#f5f7fb; border:1px solid #e1d6c5; border-radius:50%; }
.tear-v .tear-notch.top { top:-10px; left:-10px; }
.tear-v .tear-notch.bottom { bottom:-10px; left:-10px; }
.tear-h .tear-notch.left { left:-10px; top:-10px; }
.tear-h .tear-notch.right { right:-10px; top:-10px; }

.stub-label { position:absolute; right:4%; top:8%; font-size:11px; color:#b7a999; letter-spacing:2px; font-weight:700; z-index:2; }
.stub-label.right { right:3%; top:10%; }
.stub-label.left { left:4%; right:auto; top:10%; }

/* barcode area for vertical stub */
.barcode-area { position:absolute; left:10%; right:10%; bottom:5%; height:18%; display:flex; flex-direction:column; align-items:center; justify-content:flex-end; gap:6px; z-index:1; }
.barcode-lines { display:flex; align-items:flex-end; gap:2px; height:52px; }
.barcode-lines span { display:block; height:100%; background:#333; opacity:.75; }
.barcode-text { font-size:11px; color:#666; letter-spacing:1px; }

@media (max-width: 700px) {
  .ticket-card.tpl-stub { max-width: 180px; min-height: 424px; }
}
</style>
