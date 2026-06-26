import { Glitchy404 } from './ui/glitchy-404';

interface ErrorPageProps {
  message?: string;
  onRetry?: () => void;
}

export default function ErrorPage({ message = 'Something went wrong. Please try again.', onRetry }: ErrorPageProps) {
  return (
    <div className="flex flex-col items-center justify-center w-full h-full gap-6 text-center px-4">
      <Glitchy404 width={600} height={172} color="#fff" />
      <p className="text-white/50 text-sm max-w-md">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-5 py-2.5 rounded-lg bg-white/10 border border-white/15 text-white text-sm font-medium backdrop-blur-md hover:bg-white/15 transition-colors"
        >
          Try Again
        </button>
      )}
    </div>
  );
}
