import * as React from 'react';
import { cn } from '../../lib/utils';
import { fieldClasses } from './input';

const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...props }, ref) => (
    <textarea data-slot="textarea" className={cn(fieldClasses, 'min-h-[88px]', className)} ref={ref} {...props} />
  )
);
Textarea.displayName = 'Textarea';

export { Textarea };
