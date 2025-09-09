FROM tsl0922/ttyd:alpine

# Install essential packages
RUN apk update && apk add --no-cache \
    nano \
    tree \
    curl \
    git \
    htop \
    vim \
    wget \
    bash \
    less \
    grep \
	sudo \
    && rm -rf /var/cache/apk/*

# Set working directory
WORKDIR /workspace
