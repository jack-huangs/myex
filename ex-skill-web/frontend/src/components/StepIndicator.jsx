export default function StepIndicator({ current, steps }) {
  return (
    <div className="flex items-center justify-center gap-2 mb-8">
      {steps.map((label, i) => {
        const active = i === current;
        const done = i < current;
        return (
          <div key={i} className="flex items-center gap-2">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium transition-all ${
                done
                  ? 'bg-primary-500 text-white'
                  : active
                  ? 'bg-primary-100 text-primary-700 ring-2 ring-primary-300'
                  : 'bg-gray-100 text-gray-400'
              }`}
            >
              {done ? '✓' : i + 1}
            </div>
            <span
              className={`text-sm hidden sm:inline ${
                active ? 'text-primary-700 font-medium' : 'text-gray-400'
              }`}
            >
              {label}
            </span>
            {i < steps.length - 1 && (
              <div
                className={`w-8 h-0.5 hidden sm:block ${
                  done ? 'bg-primary-300' : 'bg-gray-200'
                }`}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}
