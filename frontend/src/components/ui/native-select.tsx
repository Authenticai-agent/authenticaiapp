import * as React from 'react';
import { cn } from '../../lib/utils';
import { fieldClasses } from './input';

/** A styled native <select>; keeps the browser's own picker on phones. */
const NativeSelect = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, children, ...props }, ref) => (
    <select data-slot="native-select" className={cn(fieldClasses, 'h-11 rounded-full pr-10 [&>option]:bg-popover [&>option]:text-popover-foreground', className)} ref={ref} {...props}>
      {children}
    </select>
  )
);
NativeSelect.displayName = 'NativeSelect';

export { NativeSelect };
