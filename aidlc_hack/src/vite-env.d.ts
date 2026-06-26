/// <reference types="vite/client" />

declare module '*.css' {}

declare module '*.jsx' {
  import { ComponentType } from 'react';
  const component: ComponentType<any>;
  export default component;
}
