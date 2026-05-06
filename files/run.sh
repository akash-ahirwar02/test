#!/bin/bash

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 AI Interview System Starter${NC}\n"

# Check Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Docker found${NC}"

# Check Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Docker Compose found${NC}\n"

# Menu
echo -e "${BLUE}Select option:${NC}"
echo "1) Start all services (Docker Compose)"
echo "2) Start with local Python"
echo "3) Stop all services"
echo "4) View logs"
echo "5) Pull Mistral model"
echo "6) Health check"
echo "7) Exit"
echo ""
read -p "Enter choice (1-7): " choice

case $choice in
    1)
        echo -e "\n${BLUE}Starting Docker Compose...${NC}\n"
        docker-compose -f docker-compose.yml up -d
        
        echo -e "\n${GREEN}✅ Services starting...${NC}"
        echo -e "${BLUE}Waiting for services to be ready...${NC}\n"
        
        sleep 10
        
        echo -e "${YELLOW}📌 Service Status:${NC}"
        docker-compose -f docker-compose.yml ps
        
        echo -e "\n${GREEN}🎉 All services started!${NC}"
        echo -e "${BLUE}Access app at: http://localhost:5000${NC}\n"
        echo -e "${YELLOW}Note: First model loading will take 2-3 minutes${NC}\n"
        ;;
    
    2)
        echo -e "\n${BLUE}Starting local Python setup...${NC}\n"
        
        # Create virtual environment
        python3 -m venv venv
        source venv/bin/activate
        
        # Install dependencies
        pip install -r backend/requirements.txt
        
        # Start services
        echo -e "\n${YELLOW}Starting Redis...${NC}"
        redis-server --daemonize yes
        
        echo -e "${YELLOW}Starting Ollama...${NC}"
        ollama serve &
        
        sleep 5
        
        echo -e "${YELLOW}Pulling model...${NC}"
        ollama pull mistral
        
        # Start app
        echo -e "\n${BLUE}Starting Interview App...${NC}\n"
        cd backend
        python main.py
        ;;
    
    3)
        echo -e "\n${BLUE}Stopping services...${NC}\n"
        docker-compose -f docker-compose.yml down
        echo -e "${GREEN}✅ Services stopped${NC}\n"
        ;;
    
    4)
        echo -e "\n${BLUE}Showing logs...${NC}\n"
        read -p "Which service? (ollama/redis/interview/all): " service
        if [ "$service" = "all" ]; then
            docker-compose -f docker-compose.yml logs -f
        else
            docker-compose -f docker-compose.yml logs -f $service
        fi
        ;;
    
    5)
        echo -e "\n${BLUE}Pulling Mistral model...${NC}\n"
        docker exec -it ollama ollama pull mistral
        echo -e "\n${GREEN}✅ Model pulled${NC}\n"
        ;;
    
    6)
        echo -e "\n${BLUE}Health Check${NC}\n"
        
        echo -e "${YELLOW}Ollama:${NC}"
        curl -s http://localhost:11434/api/tags > /dev/null && echo -e "${GREEN}✅ Running${NC}" || echo -e "${RED}❌ Not running${NC}"
        
        echo -e "${YELLOW}Redis:${NC}"
        redis-cli ping > /dev/null 2>&1 && echo -e "${GREEN}✅ Running${NC}" || echo -e "${RED}❌ Not running${NC}"
        
        echo -e "${YELLOW}Interview App:${NC}"
        curl -s http://localhost:5000 > /dev/null && echo -e "${GREEN}✅ Running${NC}" || echo -e "${RED}❌ Not running${NC}"
        
        echo ""
        ;;
    
    7)
        echo -e "\n${GREEN}Goodbye!${NC}\n"
        exit 0
        ;;
    
    *)
        echo -e "${RED}Invalid choice${NC}\n"
        exit 1
        ;;
esac
