FROM nginx:1.27-alpine
COPY services/web/nginx.conf.template /etc/nginx/templates/default.conf.template
COPY services/web/index.html /usr/share/nginx/html/index.html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
