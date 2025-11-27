// React JSX patterns and modern JavaScript frameworks

import React, { useState, useEffect, useContext, createContext } from 'react';
import PropTypes from 'prop-types';

// Context creation
const ThemeContext = createContext('light');

// Functional component with hooks
const UserProfile = ({ userId, onUpdate }) => {
    // State hooks
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    
    // Context hook
    const theme = useContext(ThemeContext);
    
    // Effect hook
    useEffect(() => {
        const fetchUser = async () => {
            try {
                setLoading(true);
                const response = await fetch(`/api/users/${userId}`);
                const userData = await response.json();
                setUser(userData);
                setError(null);
            } catch (err) {
                setError(err.message);
            } finally {
                setLoading(false);
            }
        };
        
        fetchUser();
    }, [userId]);
    
    // Event handlers
    const handleUpdate = (updates) => {
        setUser(prevUser => ({ ...prevUser, ...updates }));
        onUpdate(updates);
    };
    
    // Conditional rendering
    if (loading) {
        return <div className="loading">Loading user profile...</div>;
    }
    
    if (error) {
        return <div className="error">Error: {error}</div>;
    }
    
    if (!user) {
        return <div className="no-data">No user data available</div>;
    }
    
    return (
        <div className={`user-profile ${theme}`}>
            <div className="user-avatar">
                <img src={user.avatar} alt={`${user.name}'s avatar`} />
            </div>
            <div className="user-info">
                <h2>{user.name}</h2>
                <p>{user.email}</p>
                <p>Joined: {new Date(user.createdAt).toLocaleDateString()}</p>
            </div>
            <div className="user-actions">
                <button onClick={() => handleUpdate({ active: !user.active })}>
                    {user.active ? 'Deactivate' : 'Activate'}
                </button>
                <button onClick={() => handleUpdate({ lastSeen: new Date() })}>
                    Update Last Seen
                </button>
            </div>
        </div>
    );
};

// PropTypes definition
UserProfile.propTypes = {
    userId: PropTypes.string.isRequired,
    onUpdate: PropTypes.func
};

UserProfile.defaultProps = {
    onUpdate: () => {}
};

// Class component with lifecycle methods
class Counter extends React.Component {
    constructor(props) {
        super(props);
        this.state = {
            count: props.initialCount || 0,
            isIncrementing: false
        };
        this.intervalId = null;
    }
    
    // Lifecycle methods
    componentDidMount() {
        console.log('Counter component mounted');
        
        // Auto-increment if enabled
        if (this.props.autoIncrement) {
            this.startAutoIncrement();
        }
    }
    
    componentDidUpdate(prevProps, prevState) {
        if (prevState.count !== this.state.count) {
            this.props.onCountChange(this.state.count);
        }
    }
    
    componentWillUnmount() {
        this.stopAutoIncrement();
        console.log('Counter component will unmount');
    }
    
    // Custom methods
    startAutoIncrement() {
        this.intervalId = setInterval(() => {
            this.setState(prevState => ({
                count: prevState.count + 1
            }));
        }, this.props.incrementInterval || 1000);
    }
    
    stopAutoIncrement() {
        if (this.intervalId) {
            clearInterval(this.intervalId);
            this.intervalId = null;
        }
    }
    
    increment = () => {
        this.setState(prevState => ({
            count: prevState.count + 1,
            isIncrementing: true
        }));
        
        setTimeout(() => {
            this.setState({ isIncrementing: false });
        }, 100);
    };
    
    decrement = () => {
        this.setState(prevState => ({
            count: Math.max(0, prevState.count - 1)
        }));
    };
    
    reset = () => {
        this.setState({
            count: this.props.initialCount || 0
        });
    };
    
    render() {
        const { count, isIncrementing } = this.state;
        const { className } = this.props;
        
        return (
            <div className={`counter ${className} ${isIncrementing ? 'incrementing' : ''}`}>
                <h3>Count: {count}</h3>
                <div className="counter-controls">
                    <button onClick={this.decrement}>-</button>
                    <button onClick={this.increment}>+</button>
                    <button onClick={this.reset}>Reset</button>
                </div>
            </div>
        );
    }
}

Counter.propTypes = {
    initialCount: PropTypes.number,
    autoIncrement: PropTypes.bool,
    incrementInterval: PropTypes.number,
    onCountChange: PropTypes.func,
    className: PropTypes.string
};

Counter.defaultProps = {
    initialCount: 0,
    autoIncrement: false,
    incrementInterval: 1000,
    onCountChange: () => {},
    className: ''
};

// Higher-order component (HOC)
const withLoading = (WrappedComponent) => {
    return function WithLoadingComponent({ isLoading, ...props }) {
        if (isLoading) {
            return <div className="loading-overlay">Loading...</div>;
        }
        return <WrappedComponent {...props} />;
    };
};

// Custom hook
function useApi(url, options = {}) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    
    useEffect(() => {
        const fetchData = async () => {
            try {
                setLoading(true);
                const response = await fetch(url, options);
                const result = await response.json();
                setData(result);
                setError(null);
            } catch (err) {
                setError(err.message);
            } finally {
                setLoading(false);
            }
        };
        
        fetchData();
    }, [url]);
    
    return { data, loading, error };
}

// Context provider component
const ThemeProvider = ({ children }) => {
    const [theme, setTheme] = useState('light');
    
    const toggleTheme = () => {
        setTheme(prevTheme => prevTheme === 'light' ? 'dark' : 'light');
    };
    
    return (
        <ThemeContext.Provider value={{ theme, toggleTheme }}>
            <div className={`app ${theme}`}>
                {children}
            </div>
        </ThemeContext.Provider>
    );
};

// Complex component with composition
const Dashboard = ({ user }) => {
    const { data: posts, loading: postsLoading } = useApi('/api/posts');
    const { data: analytics, loading: analyticsLoading } = useApi('/api/analytics');
    
    return (
        <div className="dashboard">
            <header className="dashboard-header">
                <h1>Welcome back, {user.name}!</h1>
                <UserProfile userId={user.id} />
            </header>
            
            <main className="dashboard-content">
                <section className="analytics-section">
                    <h2>Analytics</h2>
                    {analyticsLoading ? (
                        <div>Loading analytics...</div>
                    ) : (
                        <AnalyticsCard data={analytics} />
                    )}
                </section>
                
                <section className="posts-section">
                    <h2>Recent Posts</h2>
                    {postsLoading ? (
                        <div>Loading posts...</div>
                    ) : (
                        <PostList posts={posts} />
                    )}
                </section>
                
                <section className="counter-section">
                    <h2>Activity Counter</h2>
                    <Counter 
                        initialCount={user.activityCount}
                        onCountChange={(count) => console.log('Activity count:', count)}
                    />
                </section>
            </main>
        </div>
    );
};

// Simple components for composition
const AnalyticsCard = ({ data }) => (
    <div className="analytics-card">
        <div className="metric">
            <span className="metric-label">Total Views:</span>
            <span className="metric-value">{data?.totalViews || 0}</span>
        </div>
        <div className="metric">
            <span className="metric-label">Active Users:</span>
            <span className="metric-value">{data?.activeUsers || 0}</span>
        </div>
    </div>
);

const PostList = ({ posts }) => (
    <div className="post-list">
        {posts?.map(post => (
            <article key={post.id} className="post-item">
                <h3>{post.title}</h3>
                <p>{post.excerpt}</p>
                <small>Posted: {new Date(post.createdAt).toLocaleDateString()}</small>
            </article>
        )) || <div>No posts available</div>}
    </div>
);

// Exports
export { 
    ThemeContext, 
    ThemeProvider, 
    UserProfile, 
    Counter, 
    Dashboard,
    withLoading,
    useApi
};

export default Dashboard;