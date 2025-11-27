// Function types and patterns in JavaScript

// Regular function declarations
function greetUser(name) {
    return `Hello, ${name}!`;
}

// Function with default parameters
function createUser(name, email, role = 'user') {
    return { name, email, role };
}

// Function with rest parameters
function sum(...numbers) {
    return numbers.reduce((total, num) => total + num, 0);
}

// Function with destructured parameters
function createProfile({ name, age, city = 'Unknown' }) {
    return { name, age, city };
}

// Arrow functions
const add = (a, b) => a + b;
const multiply = (a, b) => a * b;
const square = x => x * x;
const getUser = (userId) => ({ id: userId, name: `User ${userId}` });

// Arrow functions with multiple statements
const calculateDiscount = (price, discountPercent) => {
    const discountAmount = price * (discountPercent / 100);
    const finalPrice = price - discountAmount;
    return {
        originalPrice: price,
        discountAmount,
        finalPrice
    };
};

// Async functions
async function fetchUserData(userId) {
    try {
        const response = await fetch(`/api/users/${userId}`);
        const userData = await response.json();
        return userData;
    } catch (error) {
        console.error('Error fetching user:', error);
        throw error;
    }
}

// Async arrow function
const fetchPosts = async (page = 1) => {
    const response = await fetch(`/api/posts?page=${page}`);
    return response.json();
};

// Promise-based function
function getUserPreferences(userId) {
    return fetch(`/api/users/${userId}/preferences`)
        .then(response => response.json())
        .then(prefs => prefs)
        .catch(error => {
            console.error('Error loading preferences:', error);
            return null;
        });
}

// Generator functions
function* fibonacciGenerator() {
    let a = 0;
    let b = 1;
    
    while (true) {
        yield a;
        [a, b] = [b, a + b];
    }
}

// Generator with finite sequence
function* numberRange(start, end, step = 1) {
    for (let i = start; i <= end; i += step) {
        yield i;
    }
}

// Higher-order functions
function createMultiplier(factor) {
    return function(number) {
        return number * factor;
    };
}

function createValidator(validationFn, errorMessage) {
    return function(value) {
        const isValid = validationFn(value);
        return {
            isValid,
            value,
            error: isValid ? null : errorMessage
        };
    };
}

// Function that returns multiple values as object
function analyzeText(text) {
    const words = text.split(/\s+/);
    const sentences = text.split(/[.!?]+/);
    
    return {
        wordCount: words.length,
        sentenceCount: sentences.length,
        averageWordsPerSentence: words.length / sentences.length,
        characterCount: text.length
    };
}

// Recursive functions
function factorial(n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);
}

function fibonacci(n) {
    if (n <= 1) return n;
    return fibonacci(n - 1) + fibonacci(n - 2);
}

// IIFE (Immediately Invoked Function Expression)
const config = (function() {
    const secretKey = 'super-secret-key';
    const apiVersion = 'v1';
    
    return {
        getApiUrl: () => `https://api.example.com/${apiVersion}`,
        getSecretKey: () => secretKey,
        getVersion: () => apiVersion
    };
})();

// Function overloading pattern (using type checking)
function processData(data) {
    if (typeof data === 'string') {
        return data.toUpperCase();
    } else if (Array.isArray(data)) {
        return data.map(item => item.toString());
    } else if (typeof data === 'object' && data !== null) {
        return JSON.stringify(data);
    }
    return String(data);
}

// Method functions in objects
const calculator = {
    value: 0,
    
    add(n) {
        this.value += n;
        return this;
    },
    
    subtract(n) {
        this.value -= n;
        return this;
    },
    
    multiply(n) {
        this.value *= n;
        return this;
    },
    
    divide(n) {
        this.value /= n;
        return this;
    },
    
    getResult() {
        return this.value;
    },
    
    reset() {
        this.value = 0;
        return this;
    }
};

// Function with JSDoc comments for documentation
/**
 * Calculates the compound interest over time.
 * @param {number} principal - The initial amount of money
 * @param {number} rate - The annual interest rate (as decimal)
 * @param {number} time - The time in years
 * @param {number} compoundFrequency - How often interest is compounded per year
 * @returns {number} The final amount after compound interest
 */
function calculateCompoundInterest(principal, rate, time, compoundFrequency = 1) {
    const amount = principal * Math.pow((1 + rate / compoundFrequency), compoundFrequency * time);
    return amount;
}