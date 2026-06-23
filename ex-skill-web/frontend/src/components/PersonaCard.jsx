export default function PersonaCard({ persona, onDelete, onLetGo, onClick }) {
  return (
    <div
      onClick={onClick}
      className={`bg-white rounded-xl p-5 shadow-sm border transition-all hover:shadow-md cursor-pointer ${
        persona.is_let_go ? 'border-gray-200 opacity-70' : 'border-gray-100 hover:border-primary-200'
      }`}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="text-lg font-semibold text-gray-900 truncate">
              {persona.name}
              {persona.is_let_go && (
                <span className="ml-2 text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded-full">
                  已放下
                </span>
              )}
            </h3>
          </div>

          <div className="flex flex-wrap gap-1.5 mt-2">
            {persona.mbti && (
              <span className="text-xs bg-indigo-50 text-indigo-600 px-2 py-0.5 rounded-full">
                {persona.mbti}
              </span>
            )}
            {persona.zodiac && (
              <span className="text-xs bg-amber-50 text-amber-600 px-2 py-0.5 rounded-full">
                {persona.zodiac}
              </span>
            )}
            {persona.tags?.slice(0, 3).map((tag, i) => (
              <span
                key={i}
                className="text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded-full"
              >
                {tag}
              </span>
            ))}
          </div>

          <p className="text-xs text-gray-400 mt-2">
            创建于 {new Date(persona.created_at).toLocaleDateString('zh-CN')}
            {persona.chat_count > 0 && ` · ${persona.chat_count} 条聊天记录`}
          </p>
        </div>

        <div className="flex gap-1 ml-2" onClick={e => e.stopPropagation()}>
          {!persona.is_let_go && (
            <button
              onClick={() => onLetGo?.(persona)}
              className="text-xs text-gray-400 hover:text-amber-500 px-2 py-1 rounded transition-colors"
              title="放下"
            >
              🕊️
            </button>
          )}
          <button
            onClick={() => onDelete?.(persona)}
            className="text-xs text-gray-400 hover:text-red-500 px-2 py-1 rounded transition-colors"
            title="删除"
          >
            🗑️
          </button>
        </div>
      </div>
    </div>
  );
}
