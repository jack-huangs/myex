import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import ChatBubble from '../components/ChatBubble';
import {
  getChatHistory, sendMessage, correctLastReply, clearChatHistory,
  getPersona, letGoPersona, listVersions, rollbackVersion, mergeRecords,
} from '../services/api';

const MODES = [
  { key: 'full', label: '完整', desc: '人格 + 记忆' },
  { key: 'persona', label: '人格', desc: '纯人格对话' },
  { key: 'memory', label: '回忆', desc: '记忆模式' },
];

export default function Chat() {
  const { id } = useParams();
  const navigate = useNavigate();
  const bottomRef = useRef(null);
  const inputRef = useRef(null);
  const mergeFileRef = useRef(null);

  const [persona, setPersona] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [mode, setMode] = useState('full');
  const [showMenu, setShowMenu] = useState(false);
  const [showVersions, setShowVersions] = useState(false);
  const [versions, setVersions] = useState([]);
  const [showMemory, setShowMemory] = useState(false);
  const [mergeText, setMergeText] = useState('');
  const [showMerge, setShowMerge] = useState(false);
  const [merging, setMerging] = useState(false);

  useEffect(() => { loadData(); }, [id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadData = async () => {
    try {
      setLoading(true);
      const [p, chat] = await Promise.all([getPersona(id), getChatHistory(id)]);
      setPersona(p);
      setMessages(chat.messages || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const loadVersions = async () => {
    try {
      const v = await listVersions(id);
      setVersions(v);
      setShowVersions(true);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSend = async () => {
    const text = input.trim();
    if (!text || sending) return;
    setInput('');
    setSending(true);
    setMessages(prev => [...prev, { role: 'user', content: text }]);
    try {
      const result = await sendMessage(id, text, mode);
      setMessages(prev => [...prev, { role: 'assistant', content: result.reply }]);
      if (result.mode && result.mode !== mode) {
        setMode(result.mode);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
      // 延迟聚焦：等 React 完成渲染（disabled 解除）后再聚焦
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  };

  const handleCorrect = async () => {
    const feedback = prompt('请描述哪里不对，想要怎样的回复：');
    if (!feedback) return;
    setSending(true);
    setMessages(prev => prev.slice(0, -1));
    try {
      const result = await correctLastReply(id, feedback);
      setMessages(prev => [...prev, { role: 'assistant', content: result.reply }]);
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    if (!confirm('确认清空所有聊天记录？')) return;
    try {
      await clearChatHistory(id);
      setMessages([]);
      setShowMenu(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRollback = async (version) => {
    if (!confirm(`确认回滚到 v${version}？当前对话不受影响。`)) return;
    try {
      await rollbackVersion(id, version);
      loadData();
      setShowVersions(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleMerge = async () => {
    const text = mergeText.trim();
    if (!text) return;
    const lines = text.split('\n').filter(Boolean);
    const records = [];
    for (const line of lines) {
      const meMatch = line.match(/^(?:我|me)[：:]\s*(.+)/i);
      const themMatch = line.match(/^(?:ta|对方|them|她|他)[：:]\s*(.+)/i);
      if (meMatch) records.push({ role: 'me', content: meMatch[1].trim() });
      else if (themMatch) records.push({ role: 'them', content: themMatch[1].trim() });
    }
    if (records.length === 0) {
      setError('解析失败，请使用"我：xxx / ta：xxx"格式');
      return;
    }
    setMerging(true);
    try {
      const result = await mergeRecords(id, records);
      if (result.has_new_info) {
        alert(`发现新信息！已更新到 v${result.new_version}`);
        loadData();
      } else {
        alert('没有发现新的显著信息，聊天记录已追加');
      }
      setShowMerge(false);
      setMergeText('');
    } catch (err) {
      setError(err.message);
    } finally {
      setMerging(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (loading) {
    return <div className="max-w-2xl mx-auto px-4 py-12 text-center text-gray-400">加载中...</div>;
  }

  if (!persona) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-12 text-center">
        <p className="text-gray-400 mb-4">Persona 不存在</p>
        <Link to="/list" className="text-primary-500 hover:underline">返回列表</Link>
      </div>
    );
  }

  if (persona.is_let_go) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-20 text-center animate-fade-in">
        <div className="text-6xl mb-6">🕊️</div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">你已经放下了 {persona.name}</h2>
        <p className="text-gray-500 mb-6">回忆仍在，但不再打扰。</p>
        <Link to="/list" className="text-primary-500 hover:underline">返回列表</Link>
      </div>
    );
  }

  const modeLabels = { full: 'ta', persona: 'ta', memory: '记忆助手' };

  return (
    <div className="max-w-2xl mx-auto h-[calc(100vh-3.5rem)] flex flex-col">
      {/* 头部 */}
      <div className="px-4 py-3 bg-white border-b border-gray-100 shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3 min-w-0">
            <Link to="/list" className="text-gray-400 hover:text-gray-600 shrink-0">←</Link>
            <div className="min-w-0">
              <h2 className="font-semibold text-gray-900 truncate">
                {mode === 'memory' ? `${persona.name} · 回忆` : persona.name}
              </h2>
              <p className="text-xs text-gray-400 truncate">
                {[persona.mbti, persona.zodiac, persona.conflict_style].filter(Boolean).join(' · ') || '前任'}
                {persona.merge_count > 0 && ` · 更新${persona.merge_count}次`}
              </p>
            </div>
          </div>
          <div className="relative">
            <button onClick={() => setShowMenu(!showMenu)}
              className="w-8 h-8 flex items-center justify-center rounded-lg hover:bg-gray-100 text-gray-400">⋯</button>
            {showMenu && (
              <>
                <div className="fixed inset-0 z-10" onClick={() => setShowMenu(false)} />
                <div className="absolute right-0 top-10 z-20 bg-white rounded-xl shadow-lg border border-gray-100 py-1 w-44">
                  <button onClick={() => { setShowMenu(false); handleCorrect(); }}
                    disabled={messages.length === 0 || sending}
                    className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-40">✏️ 纠正回复</button>
                  <button onClick={() => { setShowMenu(false); handleClear(); }}
                    disabled={messages.length === 0}
                    className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-40">🗑️ 清空记录</button>
                  <button onClick={() => { setShowMenu(false); setShowMerge(true); }}
                    className="w-full text-left px-4 py-2 text-sm text-indigo-600 hover:bg-indigo-50">📎 增量合并</button>
                  <button onClick={() => { setShowMenu(false); loadVersions(); }}
                    className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50">📋 版本历史</button>
                  <button onClick={() => { setShowMenu(false); setShowMemory(true); }}
                    className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50">📖 查看记忆文档</button>
                  <button onClick={() => { setShowMenu(false); navigate(`/let-go/${id}`); }}
                    className="w-full text-left px-4 py-2 text-sm text-amber-600 hover:bg-amber-50">🕊️ 放下</button>
                </div>
              </>
            )}
          </div>
        </div>

        {/* 三模式切换 */}
        <div className="flex gap-1 mt-2">
          {MODES.map(m => (
            <button
              key={m.key}
              onClick={() => setMode(m.key)}
              className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
                mode === m.key
                  ? 'bg-primary-100 text-primary-700'
                  : 'text-gray-400 hover:text-gray-600 hover:bg-gray-100'
              }`}
              title={m.desc}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {/* 错误 */}
      {error && (
        <div className="mx-4 mt-2 p-2 bg-red-50 border border-red-200 text-red-600 rounded-lg text-xs text-center">
          {error}
          <button onClick={() => setError('')} className="ml-2 underline">关闭</button>
        </div>
      )}

      {/* 模式切换提示 */}
      {messages.length === 0 && (
        <div className="px-4 py-1">
          <div className={`text-xs text-center py-1 px-3 rounded-lg mx-auto inline-block w-full ${
            mode === 'memory'
              ? 'bg-blue-50 text-blue-600'
              : mode === 'persona'
              ? 'bg-purple-50 text-purple-600'
              : 'bg-gray-50 text-gray-400'
          }`}>
            {mode === 'memory' && '🧠 回忆模式：帮你看清过去，不模拟 ta 本人'}
            {mode === 'persona' && '🎭 纯人格模式：不涉及具体共同记忆'}
            {mode === 'full' && '💬 完整模式'}
          </div>
        </div>
      )}

      {/* 消息列表 */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.length === 0 && (
          <div className="text-center py-16">
            <div className="text-4xl mb-3">💬</div>
            <p className="text-gray-400 text-sm">开始和 {persona.name} 对话</p>
          </div>
        )}
        {messages.map((msg, i) => {
          const label = msg.role === 'user' ? 'user' : modeLabels[mode] || 'assistant';
          return <ChatBubble key={i} role={msg.role === 'user' ? 'user' : 'assistant'} content={msg.content} />;
        })}
        {sending && (
          <div className="flex justify-start message-in">
            <div className="bg-white border border-gray-200 rounded-2xl rounded-bl-md px-4 py-2.5 shadow-sm">
              <span className="typing-cursor text-gray-400 text-sm">正在输入</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* 输入框 */}
      <div className="px-4 py-3 bg-white border-t border-gray-100 shrink-0">
        <div className="flex gap-2">
          <textarea ref={inputRef} value={input} onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={mode === 'memory' ? '想回忆什么？' : `给 ${persona.name} 发消息...`}
            rows={1} disabled={sending}
            className="flex-1 px-3 py-2.5 border border-gray-200 rounded-xl resize-none focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none text-sm disabled:bg-gray-50" />
          <button onClick={handleSend} disabled={!input.trim() || sending}
            className="px-4 py-2.5 bg-primary-500 hover:bg-primary-600 disabled:bg-gray-200 disabled:text-gray-400 text-white rounded-xl font-medium transition-all shrink-0">发送</button>
        </div>
      </div>

      {/* ── 弹窗：版本历史 ── */}
      {showVersions && (
        <Modal onClose={() => setShowVersions(false)}>
          <h3 className="font-semibold text-gray-900 mb-2">版本历史</h3>
          <p className="text-xs text-gray-400 mb-3">当前: v{persona.version} · 可回滚到任意历史版本</p>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {versions.length === 0 && <p className="text-sm text-gray-400 text-center py-4">暂无历史版本</p>}
            {versions.map(v => (
              <div key={v.version} className={`flex items-center justify-between p-2 rounded-lg text-sm ${
                v.version === persona.version ? 'bg-primary-50' : 'bg-gray-50'
              }`}>
                <div>
                  <span className="font-medium text-gray-700">v{v.version}</span>
                  <span className="text-gray-400 ml-2">{v.description}</span>
                  <div className="text-xs text-gray-300">{new Date(v.created_at).toLocaleString('zh-CN')}</div>
                </div>
                {v.version !== persona.version && (
                  <button onClick={() => handleRollback(v.version)}
                    className="text-xs text-primary-500 hover:text-primary-700 px-2 py-1">回滚到此</button>
                )}
              </div>
            ))}
          </div>
        </Modal>
      )}

      {/* ── 弹窗：记忆文档 ── */}
      {showMemory && (
        <Modal onClose={() => setShowMemory(false)}>
          <h3 className="font-semibold text-gray-900 mb-2">记忆文档</h3>
          <div className="max-h-80 overflow-y-auto text-sm text-gray-700 leading-relaxed whitespace-pre-wrap bg-gray-50 rounded-lg p-3">
            {persona.memory_doc || '暂无记忆文档'}
          </div>
        </Modal>
      )}

      {/* ── 弹窗：增量合并 ── */}
      {showMerge && (
        <Modal onClose={() => setShowMerge(false)}>
          <h3 className="font-semibold text-gray-900 mb-2">增量合并新记录</h3>
          <p className="text-xs text-gray-400 mb-3">粘贴新的聊天记录，AI 将分析增量信息并合并</p>
          <textarea value={mergeText} onChange={e => setMergeText(e.target.value)}
            placeholder="我：最近怎么样&#10;ta：挺好的，你呢"
            rows={6}
            className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm font-mono resize-y focus:ring-2 focus:ring-primary-200 outline-none mb-3" />
          <div className="flex gap-2 justify-end">
            <button onClick={() => setShowMerge(false)}
              className="px-3 py-1.5 text-sm text-gray-500 hover:bg-gray-100 rounded-lg">取消</button>
            <button onClick={handleMerge} disabled={merging || !mergeText.trim()}
              className="px-3 py-1.5 text-sm bg-primary-500 hover:bg-primary-600 disabled:bg-gray-300 text-white rounded-lg">
              {merging ? '合并中...' : '分析并合并'}
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}

function Modal({ children, onClose }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-white rounded-2xl p-5 mx-4 max-w-md w-full shadow-xl" onClick={e => e.stopPropagation()}>
        {children}
      </div>
    </div>
  );
}
