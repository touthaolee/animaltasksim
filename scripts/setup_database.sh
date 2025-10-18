#!/bin/bash
# Database Setup Script for AnimalTaskSim Web App

set -e

echo "🗄️  AnimalTaskSim Database Setup"
echo "================================"
echo ""

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
else
    echo "⚠️  .env file not found. Using defaults from .env.example"
    export $(cat .env.example | grep -v '^#' | xargs)
fi

# MySQL connection details
MYSQL_CONTAINER=${MYSQL_CONTAINER:-mysql-vibecode}
DB_NAME=${MYSQL_DATABASE:-animaltasksim}
DB_USER=${MYSQL_USER:-animaltasksim_user}
DB_PASSWORD=${MYSQL_PASSWORD:-changeme}

echo "📋 Configuration:"
echo "   Container: $MYSQL_CONTAINER"
echo "   Database:  $DB_NAME"
echo "   User:      $DB_USER"
echo ""

# Check if MySQL container is running
if ! docker ps | grep -q $MYSQL_CONTAINER; then
    echo "❌ MySQL container '$MYSQL_CONTAINER' is not running"
    echo "   Please start it first or update MYSQL_CONTAINER in .env"
    exit 1
fi

echo "✅ MySQL container is running"
echo ""

# Read root password
read -sp "Enter MySQL root password: " MYSQL_ROOT_PASSWORD
echo ""
echo ""

# Test connection
echo "🔌 Testing MySQL connection..."
if ! docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" -e "SELECT 1;" > /dev/null 2>&1; then
    echo "❌ Failed to connect to MySQL. Please check your root password."
    exit 1
fi

echo "✅ MySQL connection successful"
echo ""

# Create database
echo "📊 Creating database '$DB_NAME'..."
docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" <<EOF
CREATE DATABASE IF NOT EXISTS $DB_NAME CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EOF

echo "✅ Database created"
echo ""

# Create user
echo "👤 Creating user '$DB_USER'..."
docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" <<EOF
CREATE USER IF NOT EXISTS '$DB_USER'@'%' IDENTIFIED BY '$DB_PASSWORD';
GRANT ALL PRIVILEGES ON $DB_NAME.* TO '$DB_USER'@'%';
FLUSH PRIVILEGES;
EOF

echo "✅ User created and privileges granted"
echo ""

# Create tables
echo "📋 Creating database schema..."
docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" $DB_NAME <<'EOF'
-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    is_admin BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL,
    INDEX idx_username (username),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Experiments table
CREATE TABLE IF NOT EXISTS experiments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    run_id VARCHAR(100) UNIQUE NOT NULL,
    user_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    task VARCHAR(50) NOT NULL,
    agent VARCHAR(50) NOT NULL,
    status ENUM('queued', 'running', 'paused', 'completed', 'failed', 'cancelled') DEFAULT 'queued',
    config JSON NOT NULL,
    seed INT,
    episodes INT,
    trials_per_episode INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL,
    file_path VARCHAR(500),
    error_message TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_task (task),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Metrics table (aggregated metrics per episode)
CREATE TABLE IF NOT EXISTS metrics (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    episode INT NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    INDEX idx_experiment_episode (experiment_id, episode),
    INDEX idx_metric_name (metric_name),
    UNIQUE KEY unique_metric (experiment_id, episode, metric_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Training progress table
CREATE TABLE IF NOT EXISTS training_progress (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    episode INT NOT NULL,
    total_episodes INT NOT NULL,
    trials_completed INT NOT NULL,
    avg_reward FLOAT,
    avg_accuracy FLOAT,
    avg_rt FLOAT,
    loss FLOAT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    INDEX idx_experiment (experiment_id),
    INDEX idx_timestamp (timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    id VARCHAR(64) PRIMARY KEY,
    user_id INT NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_expires (expires_at),
    INDEX idx_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- API Keys table (for programmatic access)
CREATE TABLE IF NOT EXISTS api_keys (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    key_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100) NOT NULL,
    last_used TIMESTAMP NULL,
    expires_at TIMESTAMP NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user (user_id),
    INDEX idx_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Experiment tags table (for organization)
CREATE TABLE IF NOT EXISTS tags (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    color VARCHAR(7),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Experiment-Tag relationship
CREATE TABLE IF NOT EXISTS experiment_tags (
    experiment_id INT NOT NULL,
    tag_id INT NOT NULL,
    PRIMARY KEY (experiment_id, tag_id),
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Shared experiments (collaboration)
CREATE TABLE IF NOT EXISTS experiment_shares (
    id INT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    shared_with_user_id INT NOT NULL,
    permission ENUM('view', 'edit') DEFAULT 'view',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    FOREIGN KEY (shared_with_user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_share (experiment_id, shared_with_user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
EOF

echo "✅ Schema created successfully"
echo ""

# Create demo user
echo "👤 Creating demo user..."
DEMO_PASSWORD_HASH='$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyEZeZJvjHqS' # password: demo123
docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" $DB_NAME <<EOF
INSERT IGNORE INTO users (username, email, password_hash, is_admin)
VALUES ('demo', 'demo@animaltasksim.local', '$DEMO_PASSWORD_HASH', TRUE);
EOF

echo "✅ Demo user created (username: demo, password: demo123)"
echo ""

# Summary
echo "🎉 Database setup complete!"
echo ""
echo "📝 Summary:"
echo "   Database:  $DB_NAME"
echo "   User:      $DB_USER"
echo "   Tables:    users, experiments, metrics, training_progress, sessions,"
echo "              api_keys, tags, experiment_tags, experiment_shares"
echo ""
echo "🔐 Demo credentials:"
echo "   Username:  demo"
echo "   Password:  demo123"
echo ""
echo "📚 Next steps:"
echo "   1. Copy .env.example to .env and update credentials"
echo "   2. Update MYSQL_PASSWORD in .env with your chosen password"
echo "   3. Run: docker compose -f docker-compose.webapp.yml up --build"
echo ""
