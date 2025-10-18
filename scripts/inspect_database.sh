#!/bin/bash
# Quick database inspection script

MYSQL_CONTAINER=${MYSQL_CONTAINER:-mysql-vibecode}
DB_NAME=${MYSQL_DATABASE:-animaltasksim}

echo "🔍 AnimalTaskSim Database Inspector"
echo "===================================="
echo ""

# Read root password
read -sp "Enter MySQL root password: " MYSQL_ROOT_PASSWORD
echo ""
echo ""

# Show databases
echo "📊 Available databases:"
docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" -e "SHOW DATABASES;" 2>/dev/null

echo ""

# Check if animaltasksim database exists
if docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" -e "USE $DB_NAME;" 2>/dev/null; then
    echo "✅ Database '$DB_NAME' exists"
    echo ""
    
    echo "📋 Tables in $DB_NAME:"
    docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" $DB_NAME -e "SHOW TABLES;" 2>/dev/null
    echo ""
    
    echo "👥 Users count:"
    docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" $DB_NAME -e "SELECT COUNT(*) as total_users FROM users;" 2>/dev/null
    echo ""
    
    echo "🧪 Experiments count:"
    docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" $DB_NAME -e "SELECT COUNT(*) as total_experiments FROM experiments;" 2>/dev/null
    echo ""
    
    echo "📊 Recent experiments:"
    docker exec $MYSQL_CONTAINER mysql -u root -p"$MYSQL_ROOT_PASSWORD" $DB_NAME -e "SELECT id, run_id, task, agent, status, created_at FROM experiments ORDER BY created_at DESC LIMIT 5;" 2>/dev/null
else
    echo "❌ Database '$DB_NAME' does not exist"
    echo "   Run ./scripts/setup_database.sh to create it"
fi
