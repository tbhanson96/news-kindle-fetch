FROM docker.io/linuxserver/calibre:9.20.0@sha256:c70c417326a95bd2c72454c1c50448887af416b45ecc97145a4d7731b7b22612


RUN apt update
RUN curl -fsSL https://deb.nodesource.com/setup_24.x | sudo -E bash -
RUN apt install nodejs

# Keep browser binaries outside the base image's ephemeral /config volume.
ENV XDG_DATA_HOME=/opt/calibre-data
RUN calibre-debug -c "from calibre.web.automate.download_deps import live_module; m = live_module(); print(m.camoufox_binary()); print(m.browserforge_data())"

ENV OAUTH_ID=oauth_id
ENV OAUTH_SECRET=oauth_secret
ENV OAUTH_REFRESH_TOKEN=oauth_refresh_token
ENV HOMESERVER_API_KEY=homeserver_api_key
ENV NEWSPAPER_UPLOAD_URL=https://files.timbhanson.com/api/ebooks/newspapers

RUN mkdir -p /opt/app
WORKDIR /opt/app
RUN mkdir out

COPY package*.json ./
RUN npm ci --omit=dev
COPY dist ./dist
COPY scripts ./scripts
COPY nytimes.recipe ./
COPY economist.recipe ./
COPY atlantic.recipe ./
COPY create-nytimes-cover.sh ./
COPY nytimes.png ./

ENTRYPOINT ["npm", "run", "start:prod", "--"]
