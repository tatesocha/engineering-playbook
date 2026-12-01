FROM node:22-slim
WORKDIR /app
COPY . .
RUN npm ci && npm run build
USER root
CMD ["npm", "start"]
