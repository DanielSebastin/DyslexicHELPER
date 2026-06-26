// Extend Window for Web Speech API (Chrome/Edge)
export {};

declare global {
  interface Window {
    SpeechRecognition: any;
    webkitSpeechRecognition: any;
  }
}
