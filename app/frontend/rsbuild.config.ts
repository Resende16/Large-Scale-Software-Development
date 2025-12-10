import {defineConfig} from "@rsbuild/core";
import {pluginReact} from "@rsbuild/plugin-react";
import {pluginModuleFederation} from "@module-federation/rsbuild-plugin";
import moduleFederationConfig from "./module-federation.config";
import {defaultAllowedOrigins} from '@rsbuild/core';

export default defineConfig({
        plugins: [pluginReact(), pluginModuleFederation(moduleFederationConfig)],
        server: {
            port: 3099,
            host: "0.0.0.0"
        },
        output: {
            assetPrefix: 'auto',
        },
        source: {
            define: {'import.meta.env.API_HOST': JSON.stringify(process.env.API_HOST)}
        },
        html: {
            title: 'Moderation Page' 
        }
    }
);
