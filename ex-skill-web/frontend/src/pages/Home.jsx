import { Link } from 'react-router-dom';

export default function Home() {
  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      {/* Hero */}
      <div className="text-center animate-fade-in">
        <div className="text-6xl mb-6">💔</div>
        <h1 className="text-4xl font-bold text-gray-900 mb-3">
          ex-skill
        </h1>
        <p className="text-xl text-gray-500 mb-2">
          将回忆蒸馏成 Skill
        </p>
        <p className="text-gray-400 mb-8">
          不是为了挽回，是为了记住
        </p>

        <div className="flex gap-3 justify-center flex-wrap">
          <Link
            to="/intake"
            className="bg-primary-500 hover:bg-primary-600 text-white px-6 py-3 rounded-xl font-medium transition-all hover:shadow-lg hover:-translate-y-0.5"
          >
            对话式引导创建
          </Link>
          <Link
            to="/create"
            className="bg-white hover:bg-gray-50 text-gray-700 px-6 py-3 rounded-xl font-medium border border-gray-200 transition-all hover:shadow"
          >
            表单快速创建
          </Link>
          <Link
            to="/list"
            className="bg-white hover:bg-gray-50 text-gray-700 px-6 py-3 rounded-xl font-medium border border-gray-200 transition-all hover:shadow"
          >
            查看列表
          </Link>
        </div>
      </div>

      {/* Features */}
      <div className="grid md:grid-cols-3 gap-6 mt-20">
        <FeatureCard
          icon="💬"
          title="对话式引导录入"
          desc="AI 像朋友聊天一样，自然引导你回忆关于 ta 的一切——无需填表，只需讲述。"
        />
        <FeatureCard
          icon="🧠"
          title="双核五层人格"
          desc="Part A 共同记忆 + Part B 人格五层（硬规则→身份→风格→情感→行为），精确还原。"
        />
        <FeatureCard
          icon="🔄"
          title="增量学习进化"
          desc="追加新聊天记录，AI 自动分析增量并合并，已有结论不受影响。支持版本回滚。"
        />
        <FeatureCard
          icon="🎭"
          title="三种对话模式"
          desc="完整模式（人格+记忆）/ 纯人格模式 / 回忆模式，不同场景随意切换。"
        />
        <FeatureCard
          icon="🏷️"
          title="完整标签体系"
          desc="MBTI + 星座 + 依恋类型 + 爱的语言 + 吵架模式 + 20+ 性格标签，结构化理解。"
        />
        <FeatureCard
          icon="🕊️"
          title="放下仪式"
          desc="一个温柔的告别：保留回忆但不删除，标记「已放下」，有仪式感地翻篇。"
        />
      </div>

      {/* Disclaimer */}
      <div className="mt-20 p-6 bg-amber-50 border border-amber-200 rounded-xl text-sm text-amber-800">
        <p className="font-medium mb-1">⚠️ 温馨提示</p>
        <p>
          本工具仅供个人情感疗愈和自我反思使用。请勿用于骚扰、侵犯他人隐私或任何不当用途。
          AI 生成的人格仅基于你提供的数据进行模拟，不代表真实人物。
          如果你正在经历严重的情感困扰，建议寻求专业心理咨询师的帮助。
        </p>
      </div>
    </div>
  );
}

function FeatureCard({ icon, title, desc }) {
  return (
    <div className="bg-white rounded-xl p-6 border border-gray-100 shadow-sm hover:shadow-md transition-all">
      <div className="text-3xl mb-3">{icon}</div>
      <h3 className="font-semibold text-gray-900 mb-1">{title}</h3>
      <p className="text-sm text-gray-500 leading-relaxed">{desc}</p>
    </div>
  );
}
