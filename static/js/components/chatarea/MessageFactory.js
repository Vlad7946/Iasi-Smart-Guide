/**
 * Builds chat message DOM nodes synchronously from templates (no custom-element upgrade).
 */
export class MessageFactory {
    static createMessage(type, content, isHtml = false) {
        const templateId = type === 'user'
            ? 'user-message-template'
            : 'assistant-message-template';
        const template = document.getElementById(templateId);
        if (!template) {
            console.error(`Message template missing: ${templateId}`);
            return null;
        }

        const clone = template.content.cloneNode(true);
        const messageEl = clone.querySelector('.message');
        const container = clone.querySelector('.message-content');
        if (!messageEl || !container) {
            console.error('Invalid message template structure');
            return null;
        }

        if (isHtml) {
            container.innerHTML = content;
        } else {
            container.textContent = content ?? '';
        }

        return messageEl;
    }
}
