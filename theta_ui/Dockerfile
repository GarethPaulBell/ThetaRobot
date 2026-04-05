FROM node:20-alpine AS build

WORKDIR /app

COPY theta_ui/package.json ./

RUN npm install

COPY theta_ui/ ./

RUN npm run build

FROM nginx:1.27-alpine

COPY theta_ui/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
