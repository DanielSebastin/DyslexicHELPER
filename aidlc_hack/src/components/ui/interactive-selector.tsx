import React, { useState, useEffect } from 'react';
import { FaStar, FaBolt, FaGem, FaCrown, FaRocket, FaShieldAlt, FaTrophy, FaMedal, FaFistRaised, FaInfinity } from 'react-icons/fa';

interface LevelOption {
  image: string;
  icon: React.ReactNode;
}

interface InteractiveSelectorProps {
  userLevel: number;
  onLevelSelect?: (level: number) => void;
}

const InteractiveSelector: React.FC<InteractiveSelectorProps> = ({ userLevel, onLevelSelect }) => {
  const [activeIndex, setActiveIndex] = useState(userLevel - 1);
  const [animatedOptions, setAnimatedOptions] = useState<number[]>([]);

  const options: LevelOption[] = [
    {
      image: 'https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=800&auto=format&fit=crop&q=80',
      icon: <FaStar size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?w=800&auto=format&fit=crop&q=80',
      icon: <FaBolt size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&auto=format&fit=crop&q=80',
      icon: <FaGem size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1519681393784-d120267933ba?w=800&auto=format&fit=crop&q=80',
      icon: <FaCrown size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1451187580459-43490279c0fa?w=800&auto=format&fit=crop&q=80',
      icon: <FaRocket size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=800&auto=format&fit=crop&q=80',
      icon: <FaShieldAlt size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1501785888041-af3ef285b470?w=800&auto=format&fit=crop&q=80',
      icon: <FaTrophy size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1462332420958-a05d1e002413?w=800&auto=format&fit=crop&q=80',
      icon: <FaMedal size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1534796636912-3b95b3ab5986?w=800&auto=format&fit=crop&q=80',
      icon: <FaFistRaised size={24} className="text-white" />,
    },
    {
      image: 'https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?w=800&auto=format&fit=crop&q=80',
      icon: <FaInfinity size={24} className="text-white" />,
    },
  ];

  const handleOptionClick = (index: number) => {
    // Only allow expanding unlocked levels
    const isUnlocked = index < userLevel;
    if (!isUnlocked) return;
    if (index !== activeIndex) {
      setActiveIndex(index);
    } else {
      // Double-click on already active = select the level
      onLevelSelect?.(index + 1);
    }
  };

  useEffect(() => {
    const timers: ReturnType<typeof setTimeout>[] = [];
    options.forEach((_, i) => {
      const timer = setTimeout(() => {
        setAnimatedOptions(prev => [...prev, i]);
      }, 180 * i);
      timers.push(timer);
    });
    return () => {
      timers.forEach(timer => clearTimeout(timer));
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="relative flex flex-col items-center justify-center w-full h-full font-sans text-white">
      {/* Level indicator */}
      <div className="w-full max-w-2xl px-6 mb-4 md:mb-6 text-center">
        <p className="text-xs md:text-sm uppercase tracking-widest text-white/50 mb-1">Your Level</p>
        <p className="text-3xl md:text-5xl font-black text-white">{userLevel}</p>
      </div>

      {/* Options Container */}
      <div className="flex w-full max-w-[900px] h-[350px] items-stretch overflow-hidden relative mx-auto px-2 sm:px-0 min-h-[200px] sm:h-[280px] md:h-[350px]">
        {options.map((option, index) => {
          const isUnlocked = index < userLevel;
          const isCurrent = index === userLevel - 1;

          return (
            <div
              key={index}
              className="relative flex flex-col justify-end overflow-hidden transition-all duration-700 ease-in-out"
              style={{
                backgroundImage: `url('${option.image}')`,
                backgroundSize: activeIndex === index && isUnlocked ? 'auto 100%' : 'auto 120%',
                backgroundPosition: 'center',
                opacity: animatedOptions.includes(index) ? 1 : 0,
                transform: animatedOptions.includes(index) ? 'translateX(0)' : 'translateX(-60px)',
                minWidth: '40px',
                borderWidth: '2px',
                borderStyle: 'solid',
                borderColor: isCurrent ? '#a78bfa' : (activeIndex === index && isUnlocked) ? '#fff' : '#292929',
                cursor: isUnlocked ? 'pointer' : 'default',
                backgroundColor: '#0d0d0f',
                boxShadow: activeIndex === index && isUnlocked ? '0 20px 60px rgba(0,0,0,0.50)' : '0 10px 30px rgba(0,0,0,0.30)',
                flex: activeIndex === index && isUnlocked ? '7 1 0%' : '1 1 0%',
                zIndex: activeIndex === index ? 10 : 1,
                position: 'relative',
                willChange: 'flex-grow, box-shadow, background-size',
              }}
              onClick={() => handleOptionClick(index)}
            >
              {/* Dark overlay for locked levels — image teases through */}
              {!isUnlocked && (
                <div className="absolute inset-0 bg-black/70 backdrop-blur-[2px] flex items-center justify-center z-10">
                  <svg className="w-5 h-5 text-white/25" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <rect width="18" height="11" x="3" y="11" rx="2" ry="2" /><path d="M7 11V7a5 5 0 0 1 10 0v4" />
                  </svg>
                </div>
              )}

              {/* Shadow gradient */}
              <div
                className="absolute left-0 right-0 pointer-events-none transition-all duration-700 ease-in-out"
                style={{
                  bottom: activeIndex === index ? '0' : '-40px',
                  height: '120px',
                  boxShadow: activeIndex === index
                    ? 'inset 0 -120px 120px -120px #000, inset 0 -120px 120px -80px #000'
                    : 'inset 0 -120px 0px -120px #000, inset 0 -120px 0px -80px #000',
                }}
              />

              {/* Label */}
              <div className="absolute left-0 right-0 bottom-0 flex items-center justify-center h-full z-20 pointer-events-none px-2">
                {activeIndex === index && isUnlocked ? (
                  /* Expanded: show icon + number side by side at bottom */
                  <div className="absolute left-0 right-0 bottom-5 flex items-center justify-start px-4 gap-3">
                    <div className="min-w-[40px] max-w-[40px] h-[40px] flex items-center justify-center rounded-full bg-[rgba(32,32,32,0.85)] backdrop-blur-[10px] flex-shrink-0">
                      {option.icon}
                    </div>
                    <div className="text-white whitespace-pre relative">
                      <div className="font-bold text-2xl">{index + 1}</div>
                      {isCurrent ? (
                        <div className="text-xs uppercase tracking-wider text-purple-300 font-semibold mt-0.5">Current</div>
                      ) : (
                        <div className="text-xs text-white/40 mt-0.5">Tap to enter</div>
                      )}
                    </div>
                  </div>
                ) : (
                  /* Contracted: center icon vertically */
                  <div className="flex items-center justify-center w-full h-full">
                    <div className="w-[36px] h-[36px] flex items-center justify-center rounded-full bg-[rgba(32,32,32,0.85)] backdrop-blur-[10px] flex-shrink-0">
                      {option.icon}
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default InteractiveSelector;
