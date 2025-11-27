// ES6+ JavaScript features and modern syntax

// ES6 imports/exports
import { useState, useEffect } from 'react';
import axios from 'axios';
import * as utils from './utils.js';

// Dynamic import
async function loadModule() {
    const module = await import('./dynamic-module.js');
    return module.default;
}

// ES6 classes with inheritance and decorators
class Animal {
    constructor(name, species) {
        this.name = name;
        this.species = species;
    }
    
    speak() {
        return `${this.name} makes a sound.`;
    }
    
    static getKingdom() {
        return 'Animalia';
    }
}

class Dog extends Animal {
    constructor(name, breed) {
        super(name, 'Canine');
        this.breed = breed;
    }
    
    speak() {
        return `${this.name} barks!`;
    }
    
    fetch() {
        return `${this.name} is fetching...`;
    }
}

// Async/await functions
async function fetchUserData(userId) {
    try {
        const response = await axios.get(`/api/users/${userId}`);
        return response.data;
    } catch (error) {
        console.error('Failed to fetch user:', error);
        throw error;
    }
}

// Async arrow function
const fetchPosts = async () => {
    const response = await axios.get('/api/posts');
    return response.data;
};

// Generator functions
function* numberGenerator() {
    let i = 0;
    while (true) {
        yield i++;
    }
}

// Array methods with arrow functions
const users = [
    { name: 'Alice', age: 30 },
    { name: 'Bob', age: 25 }
];

const userNames = users.map(user => user.name);
const adults = users.filter(user => user.age >= 18);

// Destructuring and spread operators
const { name, age } = users[0];
const userCopy = { ...users[0], active: true };
const userArray = [...users, { name: 'Charlie', age: 35 }];

// Template literals with expressions
const greeting = `Hello ${name}, you are ${age} years old!`;

// Optional chaining and nullish coalescing
const userCity = user?.address?.city ?? 'Unknown';

// CommonJS exports for compatibility
module.exports = { Dog, fetchUserData };
exports.default = { Animal, users };