import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import ChatBubble from '../components/ChatBubble';
import { startIntake, continueIntake, createPersona } from '../services/api';

export default function Intake() {
  const navigate = useNavigate();
  const bottomRef = useRef(null);
  const inputRef = useRef(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [isComplete, setIsComplete] = useState(false);
  const [error, setError] = useState('');
  const [collected, setCollected] = useState('{}');

  // 初始化：AI 先问第一个问题
  useEffect(() => {
    (async () => {
      try {
        const resp = await startIntake();
        setMessages([
          { role: 'system', content: '你好！我会像朋友聊天一样引导你回忆关于 ta 的事情。准备好了吗？' },
          { role: 'assistant', content: resp.reply },
        ]);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
        inputRef.current?.focus();
      }
    })();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    const text = input.trim();
    if (!text || sending) return;
    setInput('');
    setSending(true);
    setMessages(prev => [...prev, { role: 'user', content: text }]);

    try {
      const resp = await continueIntake(text, collected);
      setMessages(prev => [...prev, { role: 'assistant', content: resp.reply }]);
      if (resp.is_complete) {
        setIsComplete(true);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  };

  const handleSkip = () => {
    navigate('/create');
  };

  const handleProceed = () => {
    navigate('/create');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (loading) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-12 text-center text-gray-400">
        正在准备对话...
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto h-[calc(100vh-3.5rem)] flex flex-col">
      {/* 头部 */}
      <div className="px-4 py-3 bg-white border-b border-gray-100 flex items-center justify-between shrink-0">
        <h2 className="font-semibold text-gray-900">对话式引导录入</h2>
        <div className="flex gap-2">
          <button onClick={handleSkip} className="text-sm text-gray-400 hover:text-gray-600 px-2 py-1">
            跳过 → 表单填写
          </button>
        </div>
      </div>

      {error && (
        <div className="mx-4 mt-2 p-2 bg-red-50 border border-red-200 text-red-600 rounded-lg text-xs text-center">
          {error}
          <button onClick={() => setError('')} className="ml-2 underline">关闭</button>
        </div>
      )}

      {/* 消息列表 */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-3">
        {messages.map((msg, i) => {
          if (msg.role === 'system') {
            return (
              <div key={i} className="text-center text-xs text-gray-300 py-1">
                {msg.content}
              </div>
            );
          }
          return <ChatBubble key={i} role={msg.role} content={msg.content} />;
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

      {/* 底部 */}
      <div className="px-4 py-3 bg-white border-t border-gray-100 shrink-0 space-y-2">
        {isComplete ? (
          <div className="flex gap-2 justify-center">
            <div className="bg-green-50 border border-green-200 rounded-lg px-4 py-2 text-sm text-green-700 text-center flex-1">
              ✅ 信息收集得差不多了！继续填写表单完成创建
            </div>
          </div>
        ) : (
          <div className="flex gap-2">
            <textarea
              ref={inputRef}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="说说关于 ta 的事..."
              rows={2}
              disabled={sending}
              className="flex-1 px-3 py-2.5 border border-gray-200 rounded-xl resize-none focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none text-sm disabled:bg-gray-50"
            />
            <button
              onClick={handleSend}
              disabled={!input.trim() || sending}
              className="px-4 py-2.5 bg-primary-500 hover:bg-primary-600 disabled:bg-gray-200 text-white rounded-xl font-medium transition-all shrink-0 self-end"
            >
              发送
            </button>
          </div>
        )}
        <div className="flex justify-center gap-3">
          <button
            onClick={handleProceed}
            className="text-sm text-primary-500 hover:text-primary-600"
          >
            前往表单完成创建 →
          </button>
        </div>
      </div>
    </div>
  );
}
