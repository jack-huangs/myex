import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import StepIndicator from '../components/StepIndicator';
import { createPersona, uploadAndParseChat } from '../services/api';

const STEPS = ['基本信息', '聊天记录', '主观描述', '确认创建'];

export default function Create() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // 表单数据
  const [form, setForm] = useState({
    name: '',
    slug: '',
    mbti: '',
    zodiac: '',
    attachment_style: '',
    love_language: '',
    conflict_style: '',
    personalityTags: '',
    chatText: '',
    chatRecords: [],
    subjective_description: '',
    speaking_style_notes: '',
    tags: '',
    meName: '',
  });

  // 文件上传状态
  const [fileUploading, setFileUploading] = useState(false);
  const [fileResult, setFileResult] = useState(null);
  const [dragOver, setDragOver] = useState(false);

  const update = (field, value) => setForm(f => ({ ...f, [field]: value }));

  // 纯函数：解析聊天记录文本（不修改 state）
  // 支持多种格式：我：xxx / 对方：xxx / [我] xxx / (我) xxx / 我: xxx
  const parseChatPure = () => {
    const raw = form.chatText.trim();
    if (!raw) return [];

    const lines = raw.split('\n');
    const records = [];
    let currentRole = null;

    // 多种"我"和"对方"的标记模式
    const meMarkers = /^(?:我|me|自己|本人)[：:\s]|^\[我\]|^\(我\)|^【我】/i;
    const themMarkers = /^(?:ta|对方|them|她|他|ex|前任|对方|女友|男友)[：:\s]|^\[(?:ta|对方|她|他)\]/i;

    // 微信导出时间戳: "2024-01-01 12:00:00 用户名"
    const wxTimestamp = /^\d{2,4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?\s+/;

    // 检测是否为微信导出格式
    const hasWxTimestamps = lines.slice(0, 5).some(l => wxTimestamp.test(l));

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;

      // 跳过纯日期/系统消息
      if (/^(?:系统消息|System|\d+年\d+月\d+日|星期[一二三四五六日])/.test(trimmed)) continue;

      // 微信导出格式：先剥离时间戳
      let content = trimmed;
      if (hasWxTimestamps) {
        content = trimmed.replace(wxTimestamp, '');
      }

      // 尝试匹配"我"的标记
      const meMatch = content.match(meMarkers);
      // 尝试匹配"对方"的标记
      const themMatch = content.match(themMarkers);

      if (meMatch && !themMatch) {
        const msg = content.replace(meMarkers, '').trim();
        if (msg) {
          currentRole = 'me';
          records.push({ role: 'me', content: msg });
        }
      } else if (themMatch && !meMatch) {
        const msg = content.replace(themMarkers, '').trim();
        if (msg) {
          currentRole = 'them';
          records.push({ role: 'them', content: msg });
        }
      } else if (!meMatch && !themMatch && currentRole && records.length > 0) {
        // 无标记的续行，追加到上一条
        records[records.length - 1].content += '\n' + content;
      } else if (!meMatch && !themMatch && records.length === 0) {
        // 没有任何标记的情况：自动作为交替对话处理
        // 第一条当作对方的消息
        if (content && content.length > 1) {
          currentRole = 'them';
          records.push({ role: 'them', content });
        }
      }
    }

    // 如果一条都没解析出来，尝试按空行分段，交替分配角色
    if (records.length === 0) {
      // 按双换行分段
      const blocks = raw.split(/\n\s*\n/).filter(b => b.trim());
      if (blocks.length >= 2) {
        blocks.forEach((block, i) => {
          const role = i % 2 === 0 ? 'them' : 'me';
          records.push({ role, content: block.trim() });
        });
      }
    }

    return records;
  };

  // 将解析结果转为可编辑文本格式
  const recordsToText = (records) => {
    return records.map(r =>
      `${r.role === 'me' ? '我' : 'ta'}：${r.content}`
    ).join('\n');
  };

  // 文件上传处理
  const handleFileUpload = async (file) => {
    setFileUploading(true);
    setFileResult(null);
    setError('');
    try {
      const result = await uploadAndParseChat(file, form.meName);
      setFileResult(result);
      // 将解析结果写入文本框
      const text = recordsToText(result.records);
      update('chatText', text);
    } catch (err) {
      setError(`文件解析失败: ${err.message}`);
    } finally {
      setFileUploading(false);
    }
  };

  const handleFileDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) handleFileUpload(file);
  };

  const handleFileSelect = (e) => {
    const file = e.target?.files?.[0];
    if (file) handleFileUpload(file);
  };

  const handleNext = () => {
    if (step === 0 && !form.name.trim()) {
      setError('请至少填写名字');
      return;
    }
    if (step === 1 && !form.chatText.trim()) {
      setError('请粘贴至少一条聊天记录');
      return;
    }
    setError('');
    setStep(s => Math.min(s + 1, STEPS.length - 1));
  };

  const handleSubmit = async () => {
    // 先解析
    const records = parseChatPure();
    if (records.length === 0) {
      setError('聊天记录解析为空，请检查格式（每行以"我："或"ta："开头）');
      setStep(1);
      return;
    }

    setLoading(true);
    setError('');

    try {
      const payload = {
        name: form.name,
        slug: form.slug || undefined,
        mbti: form.mbti || undefined,
        zodiac: form.zodiac || undefined,
        attachment_style: form.attachment_style || undefined,
        subjective_description: form.subjective_description,
        speaking_style_notes: form.speaking_style_notes || undefined,
        chat_records: records,
        personality_tags: form.personalityTags
          ? form.personalityTags.split(/[,，]/).map(t => t.trim()).filter(Boolean)
          : [],
        tags: form.tags
          ? form.tags.split(/[,，]/).map(t => t.trim()).filter(Boolean)
          : [],
        conflict_style: form.conflict_style || undefined,
      };

      const result = await createPersona(payload);
      navigate(`/chat/${result.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-8 animate-fade-in">
      <StepIndicator current={step} steps={STEPS} />

      <div className="text-center mb-4">
        <Link to="/intake" className="text-sm text-primary-500 hover:text-primary-600">
          💬 不想填表？试试对话式引导录入 →
        </Link>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
          {error}
        </div>
      )}

      {/* Step 0: 基本信息 */}
      {step === 0 && (
        <div className="bg-white rounded-xl p-6 border border-gray-100 shadow-sm space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">基本信息</h2>
          <p className="text-sm text-gray-500">填得越详细，AI 生成的人格越准确</p>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              名字 / 昵称 <span className="text-red-400">*</span>
            </label>
            <input
              type="text"
              value={form.name}
              onChange={e => update('name', e.target.value)}
              placeholder="如：小王、阿花..."
              className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none transition-all"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">MBTI</label>
              <select
                value={form.mbti}
                onChange={e => update('mbti', e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 outline-none"
              >
                <option value="">未知</option>
                {['INTJ','INTP','ENTJ','ENTP','INFJ','INFP','ENFJ','ENFP','ISTJ','ISFJ','ESTJ','ESFJ','ISTP','ISFP','ESTP','ESFP'].map(t => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">星座</label>
              <select
                value={form.zodiac}
                onChange={e => update('zodiac', e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 outline-none"
              >
                <option value="">未知</option>
                {['白羊座','金牛座','双子座','巨蟹座','狮子座','处女座','天秤座','天蝎座','射手座','摩羯座','水瓶座','双鱼座'].map(z => (
                  <option key={z} value={z}>{z}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">依恋类型</label>
            <div className="flex gap-3">
              {[
                { value: '', label: '未知' },
                { value: 'secure', label: '安全型' },
                { value: 'anxious', label: '焦虑型' },
                { value: 'avoidant', label: '回避型' },
              ].map(opt => (
                <label key={opt.value} className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    name="attachment"
                    value={opt.value}
                    checked={form.attachment_style === opt.value}
                    onChange={e => update('attachment_style', e.target.value)}
                    className="text-primary-500"
                  />
                  <span className="text-sm text-gray-600">{opt.label}</span>
                </label>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">爱的语言</label>
              <select value={form.love_language} onChange={e => update('love_language', e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 outline-none">
                <option value="">未知</option>
                {['肯定的言辞','精心的时刻','接受礼物','服务的行动','身体的接触'].map(l => (
                  <option key={l} value={l}>{l}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">吵架模式</label>
              <select value={form.conflict_style} onChange={e => update('conflict_style', e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 outline-none">
                <option value="">未知</option>
                {['冷战派','爆发派','讲道理派','先道歉型','死不认错'].map(c => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">性格标签（逗号分隔）</label>
            <input type="text" value={form.personalityTags} onChange={e => update('personalityTags', e.target.value)}
              placeholder="如: 话痨, 粘人, 刀子嘴豆腐心"
              className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none" />
            <p className="text-xs text-gray-300 mt-1">
              可选：话痨 闷骚 嘴硬心软 粘人 独立 控制欲 忽冷忽热 爱撒娇 已读不回 秒回 阴阳怪气 温柔体贴 幽默风趣 情绪化 理性派...
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">自定义标签</label>
            <input type="text"
              value={form.tags}
              onChange={e => update('tags', e.target.value)}
              placeholder="用逗号分隔，如：大学,异地,初恋"
              className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none"
            />
          </div>
        </div>
      )}

      {/* Step 1: 聊天记录 */}
      {step === 1 && (
        <div className="bg-white rounded-xl p-6 border border-gray-100 shadow-sm space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">聊天记录</h2>

          {/* ── 文件上传区域 ── */}
          <div className="space-y-3">
            <p className="text-sm text-gray-500">
              上传聊天记录文件，自动解析格式。也支持手动粘贴。
            </p>

            {/* 你的名字 */}
            <div className="flex items-center gap-3">
              <label className="text-sm text-gray-500 shrink-0">你的名字（选填）：</label>
              <input
                type="text"
                value={form.meName}
                onChange={e => update('meName', e.target.value)}
                placeholder="用于自动区分你和对方"
                className="flex-1 px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-200"
              />
            </div>

            {/* 拖拽上传区 */}
            <div
              onDragOver={e => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleFileDrop}
              className={`relative border-2 border-dashed rounded-xl p-6 text-center transition-all cursor-pointer ${
                dragOver
                  ? 'border-primary-400 bg-primary-50'
                  : 'border-gray-200 hover:border-gray-300 bg-gray-50/50'
              }`}
            >
              <input
                type="file"
                accept=".txt,.csv,.json,.html,.htm"
                onChange={handleFileSelect}
                className="absolute inset-0 opacity-0 cursor-pointer"
              />

              {fileUploading ? (
                <div className="text-sm text-gray-400">
                  <svg className="animate-spin h-5 w-5 mx-auto mb-1" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  解析中...
                </div>
              ) : fileResult ? (
                <div className="text-sm">
                  <span className="text-green-600 font-medium">✅ {fileResult.filename}</span>
                  <span className="text-gray-400 ml-2">
                    识别为 {fileResult.format}，解析出 {fileResult.total} 条对话
                  </span>
                  {fileResult.participants?.length > 0 && (
                    <span className="text-gray-400 ml-1">
                      （参与者：{fileResult.participants.join('、')}）
                    </span>
                  )}
                  <p className="text-gray-400 text-xs mt-1">点击或拖拽新文件可重新上传</p>
                </div>
              ) : (
                <div className="text-sm text-gray-400">
                  <div className="text-2xl mb-1">📂</div>
                  <p>拖拽文件到此处，或点击选择</p>
                  <p className="text-xs mt-1">支持 .txt / .csv / .json / .html，最大 10MB</p>
                </div>
              )}
            </div>
          </div>

          {/* 分隔线 */}
          <div className="flex items-center gap-3">
            <div className="flex-1 h-px bg-gray-200" />
            <span className="text-xs text-gray-300">或手动粘贴</span>
            <div className="flex-1 h-px bg-gray-200" />
          </div>

          <div className="p-3 bg-gray-50 rounded-lg text-xs text-gray-500 font-mono leading-relaxed">
            <p className="text-gray-600 mb-1 font-semibold">格式示例（任选一种即可）：</p>
            方式一（推荐）：<br />
            我：你今天吃饭了吗<br />
            ta：吃了，你呢<br /><br />
            方式二（方括号）：<br />
            [我] 在干嘛<br />
            [她] 在想你
          </div>

          <textarea
            value={form.chatText}
            onChange={e => {
              update('chatText', e.target.value);
              setFileResult(null);  // 手动编辑后清除文件上传结果
            }}
            placeholder="在此粘贴聊天记录，或上传文件自动填充..."
            rows={12}
            className="w-full px-3 py-3 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none resize-y font-mono text-sm"
          />

          {/* 实时解析预览 */}
          <PreviewPanel records={parseChatPure()} />
        </div>
      )}

      {/* Step 2: 主观描述 */}
      {step === 2 && (
        <div className="bg-white rounded-xl p-6 border border-gray-100 shadow-sm space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">主观描述</h2>
          <p className="text-sm text-gray-500">
            用你自己的话描述 ta 是什么样的人。这些主观印象和聊天记录一起构成 persona 的基础。
          </p>

          <textarea
            value={form.subjective_description}
            onChange={e => update('subjective_description', e.target.value)}
            placeholder={'例如：\n她很温柔但骨子里很倔强，喜欢用\"哈哈哈\"掩盖情绪。\n生气的时候从不直接发火，而是用沉默和冷淡回应。\n她喜欢在深夜发长消息，白天反而话很少。\n她说过最让我忘不掉的一句话是...'}
            rows={8}
            className="w-full px-3 py-3 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none resize-y text-sm"
          />

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              说话风格补充
            </label>
            <input
              type="text"
              value={form.speaking_style_notes}
              onChange={e => update('speaking_style_notes', e.target.value)}
              placeholder="如：喜欢用句号不用逗号、从不用表情包、每句话不超过10个字..."
              className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none text-sm"
            />
          </div>
        </div>
      )}

      {/* Step 3: 确认 */}
      {step === 3 && (
        <div className="bg-white rounded-xl p-6 border border-gray-100 shadow-sm space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">确认创建</h2>
          <p className="text-sm text-gray-500">AI 将分析以下数据来生成 persona</p>

          <div className="space-y-3 text-sm">
            <ConfirmRow label="名字" value={form.name} />
            <ConfirmRow label="MBTI" value={form.mbti || '未设置'} />
            <ConfirmRow label="星座" value={form.zodiac || '未设置'} />
            <ConfirmRow label="依恋类型" value={
              { secure: '安全型', anxious: '焦虑型', avoidant: '回避型' }[form.attachment_style] || '未设置'
            } />
            <ConfirmRow label="聊天记录" value={`${parseChatPure().length} 条`} />
            <ConfirmRow label="主观描述" value={form.subjective_description || '未填写'} />
            <ConfirmRow label="标签" value={form.tags || '未设置'} />
          </div>

          <div className="p-3 bg-primary-50 rounded-lg text-sm text-primary-700">
            ⚡ 点击「开始分析」后，AI 将分析聊天记录并生成 persona 提示词，这可能需要 10-30 秒。
          </div>
        </div>
      )}

      {/* 按钮 */}
      <div className="flex justify-between mt-6">
        <button
          onClick={() => setStep(s => Math.max(0, s - 1))}
          disabled={step === 0}
          className="px-4 py-2 text-sm text-gray-500 hover:text-gray-700 disabled:opacity-0 transition-all"
        >
          ← 上一步
        </button>

        {step < STEPS.length - 1 ? (
          <button
            onClick={handleNext}
            className="px-6 py-2 bg-primary-500 hover:bg-primary-600 text-white rounded-lg font-medium transition-all"
          >
            下一步 →
          </button>
        ) : (
          <button
            onClick={handleSubmit}
            disabled={loading}
            className="px-8 py-2.5 bg-primary-500 hover:bg-primary-600 disabled:bg-primary-300 text-white rounded-lg font-medium transition-all flex items-center gap-2"
          >
            {loading ? (
              <>
                <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                AI 分析中...
              </>
            ) : (
              '开始分析 →'
            )}
          </button>
        )}
      </div>
    </div>
  );
}

function ConfirmRow({ label, value }) {
  return (
    <div className="flex">
      <span className="text-gray-400 w-24 shrink-0">{label}</span>
      <span className="text-gray-700">{value}</span>
    </div>
  );
}

// 实时解析预览面板
function PreviewPanel({ records }) {
  if (records.length === 0) return null;

  // 统计我和对方的数量
  const myCount = records.filter(r => r.role === 'me').length;
  const theirCount = records.filter(r => r.role === 'them').length;

  return (
    <div className="bg-green-50 border border-green-200 rounded-lg p-3 text-sm">
      <div className="flex items-center gap-2 mb-2">
        <span className="text-green-600 text-base">✅</span>
        <span className="font-medium text-green-800">
          成功解析 {records.length} 条对话
        </span>
      </div>
      <div className="flex gap-4 text-xs text-green-700">
        <span>我：{myCount} 条</span>
        <span>ta：{theirCount} 条</span>
      </div>
      <div className="mt-2 max-h-32 overflow-y-auto space-y-1 text-xs text-gray-600 bg-white/60 rounded p-2">
        {records.slice(0, 6).map((r, i) => (
          <div key={i} className="flex gap-2">
            <span className={`shrink-0 font-medium ${r.role === 'me' ? 'text-primary-500' : 'text-blue-500'}`}>
              [{r.role === 'me' ? '我' : 'ta'}]
            </span>
            <span className="truncate">{r.content.slice(0, 60)}</span>
          </div>
        ))}
        {records.length > 6 && (
          <div className="text-gray-400 pl-8">... 还有 {records.length - 6} 条</div>
        )}
      </div>
    </div>
  );
}
