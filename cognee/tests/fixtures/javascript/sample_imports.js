// Import patterns and module systems
import React, { Component, useState } from 'react';

// Named imports
import { readFile, writeFile } from 'fs';
import { get, post, put, del } from 'axios';

// Default imports
import express from 'express';
import _ from 'lodash';

// Namespace imports
import * as moment from 'moment';

// Combined default and named imports
import Config, { API_URL, DEBUG } from './config.js';

// Dynamic imports
const loadComponent = async (componentName) => {
    const module = await import(`./components/${componentName}.js`);
    return module.default;
};

// Re-exports
export { Component, useState } from 'react';
export * as utils from './utils.js';

// CommonJS require statements
const path = require('path');
const { promisify } = require('util');
const fs = require('fs');

// Dynamic require
const moduleName = './config.js';
const config = require(moduleName);

// Mixed import patterns in different contexts
function useLibraries() {
    const browserLibs = {
        axios: require('axios'),
        lodash: require('lodash')
    };
    
    const nodeLibs = {
        fs: require('fs'),
        path: require('path')
    };
    
    return { browserLibs, nodeLibs };
}

// Conditional imports
let cryptography;
if (process.env.NODE_ENV === 'production') {
    cryptography = require('crypto');
} else {
    cryptography = await import('./mock-crypto.js');
}