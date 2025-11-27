// TypeScript import syntax examples (syntactically valid)

// Type-only imports (TypeScript specific)
import type { Config, Options } from 'external-package';

// Regular named imports
import { utils, helpers } from 'external-library';

// Default import
import DefaultExport from 'external-module';

// Mixed imports
import React, { useState, useEffect } from 'react';

// Namespace imports
import * as fs from 'fs';

// Dynamic imports
const dynamicModule = await import('./dynamic-module');

// Re-exports
export { utils, helpers };
export { default as ExportedDefault } from 'external-module';
export type { Config, Options } from 'external-package';

// Type imports with different syntax
import type DefaultType from 'external-types';
import type * as TypesNamespace from 'types-package';