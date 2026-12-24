<template>
  <CommunityPage active="tickets">
    <div class="ticket-edit-page">
      <el-card>
        <h2>{{ isEdit ? '编辑票根' : '记录新票根' }}</h2>

        <el-form :model="form" :rules="rules" ref="formRef" label-width="100px" style="max-width: 1100px; margin-top: 24px;">
          <div class="editor-layout">
            <div class="editor-form">
              <el-form-item label="体验名称" prop="title">
                <el-input v-model="form.title" placeholder="如：电影《奥本海默》、剧本杀《青川怪谈》" />
              </el-form-item>
              <el-form-item label="体验类型" prop="type">
                <el-select v-model="form.type" placeholder="请选择类型" style="width: 100%">
                  <el-option label="电影" value="电影" /><el-option label="书籍" value="书籍" />
                  <el-option label="剧本杀" value="剧本杀" /><el-option label="密室" value="密室" /><el-option label="旅游" value="旅游" />
                </el-select>
              </el-form-item>
              <el-form-item label="所属票夹">
                <el-select v-model="form.folderName" filterable allow-create default-first-option placeholder="选择或输入票夹名" style="width: 100%">
                  <el-option v-for="name in folderOptions" :key="name" :label="name" :value="name" />
                </el-select>
                <div class="field-tip">票夹公开/私密请在“我的票夹”中设置；新票根会跟随该票夹的可见性。</div>
              </el-form-item>
              <el-form-item label="我的评分" prop="rating"><el-rate v-model="form.rating" show-text /></el-form-item>
              <el-form-item label="体验日期">
                <el-date-picker v-model="form.eventDate" type="date" placeholder="选择日期" style="width: 100%;" value-format="YYYY-MM-DD" />
              </el-form-item>
              <el-form-item label="活动地点"><el-input v-model="form.venue" placeholder="如：万达影城、XX密室馆" /></el-form-item>
              <el-form-item label="体验笔记" prop="content">
                <el-input v-model="form.content" type="textarea" :rows="5" placeholder="记录下这次体验的感受吧..." />
              </el-form-item>

              <el-divider content-position="left">票根样式（可自定义）</el-divider>
              <el-form-item label="票根样式">
                <el-radio-group v-model="form.template">
                  <el-radio-button label="classic">横版门票（副券右）</el-radio-button>
                  <el-radio-button label="film">长条文艺票（副券右窄）</el-radio-button>
                  <el-radio-button label="stub">竖版纪念票（副券下）</el-radio-button>
                  <el-radio-button label="postcard">横版门票（副券左）</el-radio-button>
                </el-radio-group>
                <div class="field-tip" style="margin-top:8px;">参考你给的票根形状：含横向/竖向撕口线、锯齿边、票号/条码预留区；文字可拖动到任意位置并可添加多段文字。</div>
              </el-form-item>
              <el-form-item label="背景图片">
                <div class="bg-row">
                  <input ref="bgInputRef" class="hidden-file" type="file" accept="image/*" @change="handleBgChange" />
                  <el-button @click="triggerBg">上传背景图</el-button>
                  <el-button v-if="form.bgImage" @click="clearBg">移除背景</el-button>
                  <span class="bg-tip">可选，支持自定义票根背景图片。</span>
                </div>
              </el-form-item>

              <el-form-item label="文字元素">
                <div class="elements-editor">
                  <div class="elements-toolbar">
                    <el-select v-model="selectedId" placeholder="选择要编辑的文字" style="width: 220px">
                      <el-option v-for="el in elements" :key="el.id" :label="elementLabel(el)" :value="el.id" />
                    </el-select>
                    <el-button @click="addText">添加文字</el-button>
                    <el-button :disabled="!selectedEl" type="danger" plain @click="removeSelected">删除选中文字</el-button>
                    <el-button type="primary" plain @click="resetElements">按填写信息生成默认票根</el-button>
                  </div>
                  <div v-if="selectedEl" class="element-props">
                    <el-input v-if="selectedEl.kind==='custom'" v-model="selectedEl.text" placeholder="输入自定义文字内容" style="margin-bottom:10px" />
                    <div class="prop-row">
                      <label>字体</label>
                      <el-select v-model="selectedEl.fontFamily" style="width:160px">
                        <el-option label="默认" value="default" /><el-option label="宋体/衬线" value="serif" />
                        <el-option label="楷体" value="kai" /><el-option label="等宽" value="mono" /><el-option label="圆润" value="cute" />
                      </el-select>
                      <label>字号</label>
                      <el-input-number v-model="selectedEl.fontSize" :min="10" :max="72" />
                      <label>颜色</label>
                      <el-color-picker v-model="selectedEl.color" />
                    </div>
                    <div class="prop-row">
                      <label>字重</label>
                      <el-select v-model="selectedEl.fontWeight" style="width:120px">
                        <el-option label="正常" :value="400" /><el-option label="加粗" :value="700" />
                      </el-select>
                      <label>对齐</label>
                      <el-select v-model="selectedEl.align" style="width:120px">
                        <el-option label="居左" value="left" /><el-option label="居中" value="center" /><el-option label="居右" value="right" />
                      </el-select>
                      <label>宽度%</label>
                      <el-input-number v-model="selectedEl.w" :min="10" :max="100" />
                    </div>
                    <div class="field-tip">提示：在右侧预览票根上可直接拖动文字到任意位置；也可添加多个自定义文字。</div>
                  </div>
                </div>
              </el-form-item>

              <el-form-item>
                <el-button type="primary" @click="submitForm">保存票根</el-button>
                <el-button @click="$router.back()">取消</el-button>
              </el-form-item>
            </div>

            <div class="editor-preview">
              <div class="preview-title">票根预览（可拖动文字）</div>
              <TicketCard :ticket="previewTicket" v-model="elements" :editable="true" :selected-id="selectedId" @select="selectedId = $event" />
              <div class="field-tip preview-tip">预览中的文字可用鼠标拖动到任意位置。票夹可见性以“我的票夹”中的设置为准。</div>
            </div>
          </div>
        </el-form>
      </el-card>
    </div>
  </CommunityPage>
</template>

<script setup>
import { ref, reactive, onMounted, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import TicketCard from '../components/TicketCard.vue'
import request from '../utils/request'
import { getTicketFoldersApi } from '../api/ticket'

const route = useRoute()
const router = useRouter()
const formRef = ref(null)
const bgInputRef = ref(null)
const isEdit = ref(false)
const ticketId = ref(null)
const folderOptions = ref(['默认票夹'])
const folderMap = ref({})
const selectedId = ref('title')

const form = reactive({
  title: '', type: '', rating: 0, content: '', eventDate: '', venue: '',
  folderName: '默认票夹', isPublic: false,
  template: 'classic', bgImage: '', fontFamily: 'default', titleColor: '#303133', bodyColor: '#606266', textAlign: 'left'
})

const buildDefaultElements = () => {
  const main = form.titleColor || '#2f2a25'
  const sub = form.bodyColor || '#666055'
  const ff = form.fontFamily || 'default'
  const align = form.textAlign || 'left'
  if (form.template === 'classic') {
    return [
      { id:'type', kind:'type', x:5, y:10, w:35, fontSize:12, color:'#b07a4a', fontFamily:ff, fontWeight:700, align:'left' },
      { id:'title', kind:'title', x:5, y:26, w:58, fontSize:30, color:main, fontFamily:ff, fontWeight:700, align },
      { id:'content', kind:'content', x:5, y:48, w:58, fontSize:14, color:sub, fontFamily:ff, fontWeight:400, align },
      { id:'date', kind:'date', x:5, y:76, w:28, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
      { id:'venue', kind:'venue', x:34, y:76, w:30, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
      { id:'folder', kind:'folder', x:74, y:74, w:20, fontSize:12, color:'#8a7a68', fontFamily:ff, fontWeight:400, align:'left' },
      { id:'author', kind:'author', x:74, y:24, w:20, fontSize:12, color:'#8a7a68', fontFamily:ff, fontWeight:500, align:'left' },
    ]
  }
  if (form.template === 'film') {
    return [
      { id:'type', kind:'type', x:6, y:12, w:35, fontSize:12, color:'#a07a52', fontFamily:ff==='default'?'serif':ff, fontWeight:600, align:'left' },
      { id:'title', kind:'title', x:6, y:30, w:62, fontSize:34, color:main, fontFamily:ff==='default'?'kai':ff, fontWeight:700, align },
      { id:'content', kind:'content', x:6, y:54, w:62, fontSize:14, color:sub, fontFamily:ff==='default'?'serif':ff, fontWeight:400, align },
      { id:'date', kind:'date', x:6, y:80, w:28, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
      { id:'venue', kind:'venue', x:36, y:80, w:30, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
      { id:'folder', kind:'folder', x:78, y:74, w:17, fontSize:11, color:'#8a7a68', fontFamily:ff, fontWeight:400, align:'left' },
    ]
  }
  if (form.template === 'stub') {
    return [
      { id:'folder', kind:'folder', x:8, y:4, w:84, fontSize:12, color:'#7a6a58', fontFamily:ff, fontWeight:400, align:'left' },
      { id:'author', kind:'author', x:8, y:10, w:84, fontSize:12, color:'#7a6a58', fontFamily:ff, fontWeight:400, align:'left' },
      { id:'type', kind:'type', x:8, y:17, w:84, fontSize:12, color:'#8a6a4a', fontFamily:ff==='default'?'serif':ff, fontWeight:700, align:'left' },
      { id:'title', kind:'title', x:8, y:23, w:84, fontSize:28, color:main, fontFamily:ff==='default'?'serif':ff, fontWeight:700, align: align==='left'?'center':align },
      { id:'content', kind:'content', x:8, y:36, w:84, fontSize:14, color:sub, fontFamily:ff==='default'?'serif':ff, fontWeight:400, align: align==='left'?'center':align },
      { id:'date', kind:'date', x:8, y:55, w:84, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
      { id:'venue', kind:'venue', x:8, y:61, w:84, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
    ]
  }
  // postcard: stub left
  return [
    { id:'type', kind:'type', x:34, y:10, w:40, fontSize:12, color:'#8a6a4a', fontFamily:ff, fontWeight:700, align:'left' },
    { id:'title', kind:'title', x:34, y:26, w:58, fontSize:30, color:main, fontFamily:ff, fontWeight:700, align },
    { id:'content', kind:'content', x:34, y:48, w:58, fontSize:14, color:sub, fontFamily:ff, fontWeight:400, align },
    { id:'date', kind:'date', x:34, y:76, w:28, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
    { id:'venue', kind:'venue', x:62, y:76, w:30, fontSize:12, color:sub, fontFamily:ff, fontWeight:400, align:'left' },
    { id:'folder', kind:'folder', x:6, y:74, w:18, fontSize:12, color:'#8a7a68', fontFamily:ff, fontWeight:400, align:'left' },
    { id:'author', kind:'author', x:6, y:24, w:18, fontSize:12, color:'#8a7a68', fontFamily:ff, fontWeight:400, align:'left' },
  ]
}
const defaultElements = () => buildDefaultElements()
const elements = ref(defaultElements())

const rules = {
  title: [{ required: true, message: '请输入体验名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择体验类型', trigger: 'change' }],
  rating: [{ required: true, message: '请打分', trigger: 'change' }]
}

const selectedEl = computed(() => elements.value.find(e => e.id === selectedId.value) || null)
const selectedCustom = computed(() => !!selectedEl.value)
const elementLabel = (el) => ({ type:'类型', title:'标题', content:'笔记内容', date:'日期', venue:'地点', folder:'票夹', rating:'评分' }[el.kind] || (el.text ? `文字：${el.text.slice(0,8)}` : '自定义文字'))

const previewTicket = computed(() => ({
  ...form,
  folderName: form.folderName || '默认票夹',
  isPublic: !!folderMap.value[form.folderName || '默认票夹']?.isPublic
}))

const applyTemplateToElements = (newTpl, oldTpl) => {
  // when switching template, remap to that template's default layout but keep text/styles
  const base = buildDefaultElements()
  const byKind = new Map(elements.value.map(e => [e.kind + ':' + (e.id || ''), e]))
  const byKindOnly = new Map()
  for (const e of elements.value) if (!byKindOnly.has(e.kind)) byKindOnly.set(e.kind, e)
  const mapped = base.map(d => {
    const keep = byKindOnly.get(d.kind)
    if (!keep) return d
    const useBaseLayout = newTpl === 'stub'
    return { ...d, text: keep.text ?? d.text, color: keep.color ?? d.color, fontFamily: keep.fontFamily ?? d.fontFamily, fontSize: useBaseLayout ? d.fontSize : (keep.fontSize ?? d.fontSize), fontWeight: keep.fontWeight ?? d.fontWeight, align: useBaseLayout ? d.align : (keep.align ?? d.align) }
  })
  // keep custom texts
  const custom = elements.value.filter(e => e.kind === 'custom')
  elements.value = [...mapped, ...custom]
  if (!elements.value.find(e => e.id === selectedId.value)) selectedId.value = elements.value[0]?.id || ''
}
watch(() => form.template, (n,o) => { if (n !== o) applyTemplateToElements(n,o) })

const resetElements = () => {
  elements.value = buildDefaultElements()
  selectedId.value = elements.value[0]?.id || 'title'
}

const loadFolders = async () => {
  try {
    const res = await getTicketFoldersApi()
    const list = Array.isArray(res?.data) ? res.data : []
    folderMap.value = Object.fromEntries(list.map(f => [f.name, f]))
    const names = list.map((f) => f.name).filter(Boolean)
    folderOptions.value = names.length ? Array.from(new Set(['默认票夹', ...names])) : ['默认票夹']
  } catch {
    folderOptions.value = ['默认票夹']
  }
}

const triggerBg = () => bgInputRef.value?.click()
const clearBg = () => { form.bgImage = ''; if (bgInputRef.value) bgInputRef.value.value = '' }
const handleBgChange = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return
  if (!file.type.startsWith('image/')) { ElMessage.warning('请选择图片文件'); return }
  if (file.size > 2 * 1024 * 1024) { ElMessage.warning('背景图片请控制在 2MB 以内'); return }
  const reader = new FileReader()
  reader.onload = () => { form.bgImage = String(reader.result || '') }
  reader.readAsDataURL(file)
}

const addText = () => {
  const id = 'txt_' + Date.now() + '_' + Math.random().toString(36).slice(2,7)
  elements.value.push({ id, kind:'custom', text:'双击可改文字', x:10, y:10 + (elements.value.length*4)%50, w:40, fontSize:16, color: form.bodyColor || '#303133', fontFamily: form.fontFamily || 'default', fontWeight:400, align:'left' })
  selectedId.value = id
}
const removeSelected = () => {
  if (!selectedEl.value) return
  elements.value = elements.value.filter(e => e.id !== selectedId.value)
  selectedId.value = elements.value[0]?.id || ''
}

onMounted(async () => {
  await loadFolders()
  if (route.params.id) {
    isEdit.value = true
    ticketId.value = route.params.id
    try {
      const res = await request.get(`/api/tickets/${ticketId.value}`)
      if (res.data) {
        Object.assign(form, {
          title: res.data.title || '', type: res.data.type || '', rating: res.data.rating || 0,
          content: res.data.content || '', eventDate: res.data.eventDate || '', venue: res.data.venue || '',
          folderName: res.data.folderName || '默认票夹', isPublic: !!res.data.isPublic,
          template: res.data.template || 'classic', bgImage: res.data.bgImage || '',
          fontFamily: res.data.fontFamily || 'default', titleColor: res.data.titleColor || '#303133',
          bodyColor: res.data.bodyColor || '#606266', textAlign: res.data.textAlign || 'left'
        })
        const els = res.data?.style?.elements
        const byKind = Object.fromEntries((Array.isArray(els) ? els : []).map((e) => [e.kind, e]))
        const legacyStub = form.template === 'stub' && Number(byKind.folder?.y ?? 0) >= 75 && Number(byKind.author?.y ?? 0) >= 75
        if (Array.isArray(els) && els.length && !legacyStub) elements.value = els
        if (form.folderName && !folderOptions.value.includes(form.folderName)) folderOptions.value.push(form.folderName)
      }
    } catch (error) {
      ElMessage.error('获取票根详情失败')
    }
  }
})

const submitForm = () => {
  formRef.value.validate(async (valid) => {
    if (!valid) return
    try {
      const payload = { ...form, style: { ...(form.style || {}), elements: elements.value } }
      // 不在新建/编辑票根时单独设置票夹公开私密；由票夹设置决定
      delete payload.isPublic
      if (isEdit.value) {
        await request.put(`/api/tickets/${ticketId.value}`, payload)
        ElMessage.success('修改成功')
      } else {
        await request.post('/api/tickets', payload)
        ElMessage.success('记录成功')
      }
      router.push('/tickets')
    } catch (error) {
      ElMessage.error(error?.msg || error?.response?.data?.msg || '保存失败，请重试')
    }
  })
}
</script>

<style scoped>
.ticket-edit-page { max-width: 1280px; margin: 0 auto; }
.editor-layout { display: grid; grid-template-columns: minmax(0, 1fr) 460px; gap: 28px; align-items: start; }
.editor-form { min-width: 0; }
.editor-preview { position: sticky; top: 80px; }
.preview-title { font-size: 14px; color: #606266; margin-bottom: 10px; font-weight: 600; }
.preview-tip { margin-top: 10px; }
.bg-row { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
.hidden-file { display:none; }
.bg-tip, .field-tip { color:#909399; font-size:12px; line-height:1.6; margin-top:4px; }
.elements-editor { width:100%; border:1px solid #ebeef5; border-radius:10px; padding:14px; background:#fafcff; }
.elements-toolbar { display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-bottom:12px; }
.element-props { padding-top:8px; border-top:1px dashed #e4e7ed; }
.prop-row { display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-bottom:10px; }
.prop-row label { font-size:12px; color:#606266; }
@media (max-width: 1100px) { .editor-layout { grid-template-columns: 1fr; } .editor-preview { position: static; max-width: 520px; } }
</style>
