// Enhanced features: variables, types, decorators, and advanced patterns

// Variable declarations with various types
const API_BASE_URL = 'https://api.example.com/v1';
let currentUser = null;
var legacyVariable = 'should not be used';

const MAX_RETRY_ATTEMPTS = 3;
const DEFAULT_TIMEOUT = 5000;

// Complex object and array destructuring
const config = {
    api: {
        baseUrl: API_BASE_URL,
        timeout: DEFAULT_TIMEOUT,
        retries: MAX_RETRY_ATTEMPTS
    },
    ui: {
        theme: 'dark',
        language: 'en'
    }
};

const { api: { baseUrl, timeout, retries }, ui: { theme } } = config;
const [first, second, ...rest] = [1, 2, 3, 4, 5];

// Constants and enums (using object freeze for enum-like behavior)
const UserRole = Object.freeze({
    ADMIN: 'admin',
    MODERATOR: 'moderator',
    USER: 'user',
    GUEST: 'guest'
});

const HttpStatus = Object.freeze({
    OK: 200,
    CREATED: 201,
    BAD_REQUEST: 400,
    UNAUTHORIZED: 401,
    FORBIDDEN: 403,
    NOT_FOUND: 404,
    INTERNAL_SERVER_ERROR: 500
});

// Type annotations via JSDoc comments (TypeScript-style in JS)
/**
 * @typedef {Object} User
 * @property {string} id - Unique user identifier
 * @property {string} name - User's full name
 * @property {string} email - User's email address
 * @property {UserRole} role - User's role in the system
 * @property {Date} createdAt - Account creation timestamp
 * @property {Date} [lastLogin] - Last login timestamp (optional)
 */

/**
 * @typedef {Object} ApiResponse
 * @property {HttpStatus} status - HTTP status code
 * @property {string} message - Response message
 * @property {any} data - Response data payload
 * @property {boolean} success - Whether the request was successful
 */

// Variables with JSDoc type annotations
/** @type {User} */
let activeUser = null;

/** @type {User[]} */
const userList = [];

/** @type {Map<string, User>} */
const userCache = new Map();

/** @type {Promise<ApiResponse>} */
let pendingRequest = null;

// Decorator patterns (using higher-order functions)
function logged(target, propertyKey, descriptor) {
    const originalMethod = descriptor.value;
    
    descriptor.value = function(...args) {
        console.log(`Calling ${propertyKey} with args:`, args);
        const result = originalMethod.apply(this, args);
        console.log(`${propertyKey} returned:`, result);
        return result;
    };
    
    return descriptor;
}

function deprecated(oldMethod, newMethod) {
    return function(target, propertyKey, descriptor) {
        const originalMethod = descriptor.value;
        
        descriptor.value = function(...args) {
            console.warn(`DEPRECATED: ${propertyKey} is deprecated. Use ${newMethod} instead.`);
            return originalMethod.apply(this, args);
        };
        
        return descriptor;
    };
}

function throttle(delay) {
    return function(target, propertyKey, descriptor) {
        const originalMethod = descriptor.value;
        let lastCall = 0;
        
        descriptor.value = function(...args) {
            const now = Date.now();
            if (now - lastCall >= delay) {
                lastCall = now;
                return originalMethod.apply(this, args);
            }
        };
        
        return descriptor;
    };
}

// Class with decorators
class ApiService {
    constructor(baseUrl) {
        this.baseUrl = baseUrl;
        this.cache = new Map();
    }
    
    @logged
    @throttle(1000)
    async fetchUser(userId) {
        if (this.cache.has(userId)) {
            return this.cache.get(userId);
        }
        
        const response = await fetch(`${this.baseUrl}/users/${userId}`);
        const userData = await response.json();
        
        this.cache.set(userId, userData);
        return userData;
    }
    
    @deprecated('createUser', 'createUserWithProfile')
    async createUser(userData) {
        const response = await fetch(`${this.baseUrl}/users`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(userData)
        });
        return response.json();
    }
    
    @logged
    async createUserWithProfile(userData, profileData) {
        const response = await fetch(`${this.baseUrl}/users`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ...userData, profile: profileData })
        });
        return response.json();
    }
}

// Interface-like structures (using JSDoc)
/**
 * @interface
 * @typedef {Object} Serializable
 * @property {function(): string} serialize - Convert object to string
 * @property {function(string): void} deserialize - Populate object from string
 */

/**
 * @interface
 * @typedef {Object} Validatable
 * @property {function(): boolean} isValid - Check if object is valid
 * @property {function(): string[]} getErrors - Get validation errors
 */

// Class implementing interface-like behaviors
class DataModel {
    constructor(data) {
        /** @type {any} */
        this.data = data;
        /** @type {string[]} */
        this.errors = [];
    }
    
    // Serializable interface implementation
    serialize() {
        return JSON.stringify(this.data);
    }
    
    deserialize(jsonString) {
        try {
            this.data = JSON.parse(jsonString);
            this.errors = [];
        } catch (error) {
            this.errors.push(`Invalid JSON: ${error.message}`);
        }
    }
    
    // Validatable interface implementation
    isValid() {
        this.validate();
        return this.errors.length === 0;
    }
    
    getErrors() {
        return [...this.errors];
    }
    
    // To be implemented by subclasses
    validate() {
        throw new Error('validate() must be implemented by subclass');
    }
}

// Custom type definitions and validation functions
const Types = {
    /**
     * @param {any} value - Value to check
     * @returns {boolean} True if value is a non-empty string
     */
    isNonEmptyString: (value) => typeof value === 'string' && value.trim().length > 0,
    
    /**
     * @param {any} value - Value to check
     * @returns {boolean} True if value is a valid email
     */
    isEmail: (value) => {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return Types.isNonEmptyString(value) && emailRegex.test(value);
    },
    
    /**
     * @param {any} value - Value to check
     * @returns {boolean} True if value is a positive integer
     */
    isPositiveInteger: (value) => Number.isInteger(value) && value > 0,
    
    /**
     * @param {any} value - Value to check
     * @returns {boolean} True if value is a valid Date object
     */
    isValidDate: (value) => value instanceof Date && !isNaN(value.getTime())
};

// Constants for configuration management
const AppConfig = {
    // API Configuration
    API_ENDPOINTS: {
        USERS: '/users',
        POSTS: '/posts',
        COMMENTS: '/comments'
    },
    
    // Cache settings
    CACHE: {
        TTL: 300000, // 5 minutes
        MAX_SIZE: 1000,
        STRATEGY: 'LRU'
    },
    
    // Feature flags
    FEATURES: {
        ENABLE_LOGGING: true,
        ENABLE_CACHING: true,
        ENABLE_ANALYTICS: false
    }
};

// Freeze configuration to prevent accidental modification
Object.freeze(AppConfig.API_ENDPOINTS);
Object.freeze(AppConfig.CACHE);
Object.freeze(AppConfig.FEATURES);
Object.freeze(AppConfig);